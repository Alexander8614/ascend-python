#Imports
from pathlib import Path
import time
import sys
import os
import requests
import json
from datetime import date
import csv
import unicodedata

#Settings
USE_CACHE = True
WINDOW = 90             #Days
MINIMUM_AGE= 7          #Days
BREAKOUT_MULTIPLE = 3
EXTRA_PAGES = 5           

#Paths
CACHE_DIR = Path('cache')
RAW_PATH = CACHE_DIR / 'raw_api_data.json'
OUTPUT_PATH = Path('output') 
CSV_PATH = OUTPUT_PATH / 'videos.csv'
TXT_PATH = OUTPUT_PATH / 'report.txt'
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_PATH.mkdir(exist_ok=True)

#Constants

NO_ENV_FILE = f"""No .env file found.
Looked for: {Path('.env').resolve()}

Create that file with one line in it:
    YOUTUBE_API_KEY=your_key_here

A key comes from the Google Cloud console, under APIs & Services > Credentials."""


NO_KEY_LINE = f"""The file has no YOUTUBE_API_KEY line.
Looked in: {Path('.env').resolve()}

It needs a line that looks exactly like this:
    YOUTUBE_API_KEY=your_key_here"""


EMPTY_KEY = f"""The file has a YOUTUBE_API_KEY line, but the key part is empty.
Looked in: {Path('.env').resolve()}

It needs a line that looks exactly like this:
    YOUTUBE_API_KEY=your_key_here"""

QUOTA_EXHAUSTED = """YouTube refused the request: daily quota exhausted.
It resets at midnight Pacific time."""

BAD_REQUEST = """YouTube rejected the request and it was not retried.
Status code: {status}
This is a problem with the request, not with YouTube, so trying again now will not help."""

SERVER_ERROR = """YouTube's servers failed on {attempts} attempts in a row.
Status code: {status}
This is a problem on YouTube's side, not with the request. Try again later."""

CACHE_MISMATCH = """The cache holds {cached}, not {asked}.

Type the handle again, or type exit to stop.
To report on a different channel, stop and set USE_CACHE = False."""

NO_VIDEOS = """{handle} has no videos, so there is nothing to report on."""

NO_CACHE = """No cache found, so this run will fetch from the API.
The cache is written at the end, so the next run will be instant."""

MAX_IDS_PER_CALL = 50

COLUMNS = ['title', 'video_id', 'published', 'days_old', 'duration_seconds', 'duration_mmss', 'format', 'views', 'views_per_day', 'likes', 'comments', 'likes_per_1k', 'comments_per_1k', 'times_median', 'is_breakout', 'tags', 'is_in_the_window']

#URLs

CHANNELS_URL = 'https://www.googleapis.com/youtube/v3/channels'
PLAYLIST_ITEMS_URL = 'https://www.googleapis.com/youtube/v3/playlistItems'
VIDEOS_URL = 'https://www.googleapis.com/youtube/v3/videos'
MAX_RESULTS = 50
MAX_ATTEMPTS = 3

#Function definitions
def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)
    
def load_api_key():
    key = os.environ.get('YOUTUBE_API_KEY')
    if key:
        return key
    try: 
        with open('.env', 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('YOUTUBE_API_KEY='):
                    key = line.split('=', 1)[1].strip()
                    if key:
                        return key
                    else:
                        fail(EMPTY_KEY)
    except FileNotFoundError:
        fail(NO_ENV_FILE)
    
    # loop ended without returning, so no key line exists
    fail(NO_KEY_LINE)

def get_with_retry(url, params):
    for attempt in range(MAX_ATTEMPTS):
        response = requests.get(url, params=params, timeout=10)
        if response.ok:
            return response
        if response.status_code == 403:
            fail(QUOTA_EXHAUSTED)
        elif response.status_code <=499:
            print(response.text, file=sys.stderr)
            fail(BAD_REQUEST.format(status=response.status_code))
        time.sleep(2)
    fail(SERVER_ERROR.format(status=response.status_code,attempts=MAX_ATTEMPTS))

def duration_to_seconds(iso):
    # ISO 8601 durations look like PT15M33S, PT1H2M30S, P1DT2H30M, or P0D.
    # Everything before the T is the date part, everything after is the time part.
    if 'T' in iso:
        date_part, time_part = iso.split('T', 1)
    else:
        date_part, time_part = iso, ''

    total = 0
    if 'D' in date_part:
        days = date_part.lstrip('P').split('D', 1)[0]
        total = total + int(days) * 86400

    rest = time_part
    for letter, multiplier in (('H', 3600), ('M', 60), ('S', 1)):
        if letter in rest:
            value, rest = rest.split(letter, 1)
            total = total + int(value) * multiplier
    return total

def mmss(duration_seconds):
    minutes = duration_seconds // 60
    seconds = duration_seconds % 60
    return f'{minutes}m {seconds}s'

def calculate_days_old(video_date_published, today):
    published = date.fromisoformat(video_date_published)
    difference = today - published
    return difference.days

def calculate_format(video_duration_seconds):
    if video_duration_seconds <= 60:
        return 'short'
    elif video_duration_seconds <=600:
        return 'mid'
    else:
        return 'long'

def calculate_median(values):
    if not values:
        return None
    
    values = sorted(values)
    odd_list_index = len(values) // 2
    even_list_index_1 = len(values) // 2
    even_list_index_2 = len(values) // 2 -1
    
    if len(values) % 2 == 0:
        median = (values[even_list_index_1] + values[even_list_index_2])/2
        return median
    else:
        median = values[odd_list_index]
        return median

def strip_emoji(raw_title):
    emoji_free_title = []
    for char in raw_title:
        if unicodedata.category(char) != 'So':
            emoji_free_title.append(char)
    return ''.join(emoji_free_title)
 
def truncate_title(title):
    if len(title) <= 34:
        printing_video_title = title
    else:
        printing_video_title= title[0:33] + '…'
    return printing_video_title

def get_times_median(breakout_video):
    return breakout_video['times_median'] 

def cell(value, spec):
    # A missing number prints as a dash, never as a crash.
    if value is None:
        return '—'
    return format(value, spec)

#API key

API_KEY = load_api_key()

# ─── Getting the handle ───
print('please type the channel handle you want the report for')
channel_handle = input('> ')
# ─── Getting the data ───

if USE_CACHE and RAW_PATH.exists():

    with open(RAW_PATH, 'r', encoding= 'utf-8') as f:
                raw_api_data = json.load(f) 
                cached_handle = raw_api_data['channel_data']['items'][0]['snippet']['customUrl']
                while channel_handle.lower() != cached_handle.lower():
                    print(CACHE_MISMATCH.format(cached=cached_handle, asked=channel_handle), file=sys.stderr)
                    entry = input('> ').lower() 
                    if entry == 'exit':
                        sys.exit(0)
                    else:
                        channel_handle = entry
else:
    if USE_CACHE:
        print(NO_CACHE, file=sys.stderr)
        
    #Channel Data
    params = {'part': 'contentDetails,snippet,statistics', 'forHandle': channel_handle, 'key': API_KEY}
    response = get_with_retry(CHANNELS_URL, params)
    channel_data = response.json()
    if not channel_data.get('items'):
        fail(f'No channel found for {channel_handle}. Check the spelling.')
    if int(channel_data['items'][0]['statistics']['videoCount']) == 0:
        fail(NO_VIDEOS.format(handle=channel_handle))
        
    uploads_id = channel_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']

    all_items = []
    page_token = None
    pages = 0
    page_limit = 2 #it's a placeholder until the real limit is known
    while True:
        pages = pages + 1
        if pages > page_limit:
            print(f'Stopped after {page_limit} pages — paging is not working')
            break
        #PlaylistItems Data
        params = {'part': 'contentDetails', 'playlistId': uploads_id, 'maxResults': MAX_RESULTS, 'pageToken':page_token, 'key': API_KEY}
        response = get_with_retry(PLAYLIST_ITEMS_URL, params)
        playlist_data = response.json()
        all_items.extend(playlist_data['items'])
        page_token=playlist_data.get('nextPageToken')
        print(f'got {len(all_items)} so far, next token: {page_token}', file=sys.stderr)
        total_results = playlist_data['pageInfo']['totalResults']
        if pages == 1:
            full_pages = total_results // MAX_RESULTS
            partial_pages = 1 if total_results % MAX_RESULTS != 0 else 0
            page_limit = full_pages + partial_pages + EXTRA_PAGES
        if page_token == None:
                    break

    #Videos Data
    videos_ids=[]
    for item in all_items:
        videos_ids.append(item['contentDetails']['videoId'])

    all_videos =[]
    for i in range(0,len(videos_ids), MAX_IDS_PER_CALL):
        batch = videos_ids[i: i + MAX_IDS_PER_CALL]
        params = {'part':['contentDetails','statistics', 'snippet'], 'id': batch, 'key':API_KEY }
        response = get_with_retry(VIDEOS_URL, params) 
        all_videos.extend(response.json()['items'])
       

    raw_api_data = {'channel_data': channel_data, 'playlist_data': all_items, 'videos_data': all_videos}

    with open(RAW_PATH, 'w', encoding='utf-8') as f:
        json.dump(raw_api_data, f, indent=2)

#Using the data
channel_title = raw_api_data['channel_data']['items'][0]['snippet']['title']

videos = []
today = date.today()
too_recent = 0
excluded = 0
analysed = 0
activity = 0

#Building videos data

for item in raw_api_data['videos_data']:
    video = {}
    video['title'] = item['snippet']['title']
    video['video_id']= item['id']
    video['published'] = item['snippet']['publishedAt'][0:10]
    video['days_old'] = calculate_days_old(video['published'], today)
    video['duration_seconds'] =duration_to_seconds(item['contentDetails']['duration'])
    video['format'] = calculate_format(video['duration_seconds'])
    video['duration_mmss'] = mmss(video['duration_seconds'])
    raw_views = item['statistics'].get('viewCount')
    video['views'] = int(raw_views) if raw_views else None
    if video['views'] is None or video['days_old'] == 0:
        video['views_per_day'] = None
    else:
        video['views_per_day'] = video['views'] / video['days_old']
    raw_like_count= item['statistics'].get('likeCount')
    video['likes'] = int(raw_like_count) if raw_like_count else None 
    raw_comment_count= item['statistics'].get('commentCount')
    video['comments'] = int(raw_comment_count) if raw_comment_count else None 
    if video['likes'] == None or video['views'] ==0 or video['views'] == None:
        video['likes_per_1k'] = None
    else:    
        video['likes_per_1k'] = video['likes'] / video['views'] * 1000    
    
    if video['comments'] == None or video['views'] ==0 or video['views'] == None:
            video['comments_per_1k'] = None
    else:
        video['comments_per_1k'] = video['comments'] / video['views'] * 1000 
    video['tags'] = item['snippet'].get('tags', [])
    
    video['is_in_the_window'] = MINIMUM_AGE <= video['days_old'] <= WINDOW
    if video['days_old'] < MINIMUM_AGE:
        too_recent = too_recent + 1
    elif video['views'] is None and video['is_in_the_window']:
        excluded = excluded + 1
    elif video['views'] is not None and video['is_in_the_window']:
        analysed = analysed + 1
    if video['days_old'] <= WINDOW:
        activity = activity +1
    
    videos.append(video)

views_per_day_format = {'short': [], 'mid': [], 'long': []}
likes_per_1k_format = {'short': [], 'mid': [], 'long': []}

for video in videos:
    if video['is_in_the_window']:
            if video['views_per_day'] is not None:
                views_per_day_format[video['format']].append(video['views_per_day'])
            if video['likes_per_1k'] is not None:
                likes_per_1k_format[video['format']].append(video['likes_per_1k'])
        

median_views_per_day ={}
median_likes_per_1k = {}
for video_format in views_per_day_format:
    median_views_per_day[video_format] = calculate_median(views_per_day_format[video_format])
    median_likes_per_1k[video_format] = calculate_median(likes_per_1k_format[video_format])

for video in videos:
    mvpd = median_views_per_day[video['format']]
    if video['views_per_day'] is None or mvpd is None or mvpd == 0:
        video['times_median'] = None
    else:
        video['times_median'] = video['views_per_day'] / median_views_per_day[video['format']]

    if video['times_median'] is not None:
        video['is_breakout'] =  video['times_median'] >= BREAKOUT_MULTIPLE
    else:
        video['is_breakout'] =  None

breakout_videos = []
for video in videos:
    if video['is_breakout'] and video['is_in_the_window']:   
        breakout_videos.append(video)

breakout_videos_sorted = sorted(breakout_videos,key=get_times_median, reverse= True )

videos_breakouts_by_format ={'short': 0, 'mid': 0, 'long': 0}    
for video in breakout_videos_sorted:
   videos_breakouts_by_format[video['format']]= videos_breakouts_by_format[video['format']] + 1

early_signals_videos = []
for video in videos:
    if video['days_old'] < MINIMUM_AGE:
        early_signals_videos.append(video)



#report
report_lines = []

report_lines.append(f'CHANNEL: {channel_handle}  ({channel_title})')
report_lines.append(f'WINDOW:  published at least {MINIMUM_AGE} and at most {WINDOW} days ago')
report_lines.append(f'VIDEOS:  {analysed} analysed · {too_recent} too recent · {excluded} excluded (no view count)')
report_lines.append(f'ACTIVITY: {activity} videos published in the last {WINDOW} days · {len(videos)} on the channel')
report_lines.append('')
report_lines.append('BASELINE — typical views per day, by format')
report_lines.append('  FORMAT     COUNT   MEDIAN V/DAY   BREAKOUTS   MEDIAN LIKES/1K')
for item in views_per_day_format:
    vpd_cell = cell(median_views_per_day[item], ',.1f')
    lpk_cell = cell(median_likes_per_1k[item], ',.1f')
    report_lines.append(f'  {item:<11}{len(views_per_day_format[item]):>5}{vpd_cell:>15}{videos_breakouts_by_format[item]:>12}{lpk_cell:>18}')
report_lines.append('')
report_lines.append("BREAKOUTS — 3x or more above their format's median")
report_lines.append(f'  {"TITLE":<34} {"PUBLISHED":<12} {"FORMAT":<7}{"V/DAY":>8}{"xMED":>8}{"LIKES/1K":>11}')
if not breakout_videos_sorted:
    report_lines.append('  (none)')
else:
    for video in breakout_videos_sorted:
        printing_video_title = truncate_title(strip_emoji(video['title']))
        vpd = cell(video['views_per_day'], ',.1f')
        xmed = cell(video['times_median'], '.1f')
        lpk = cell(video['likes_per_1k'], '.1f')
        report_lines.append(f'  {printing_video_title:<34} {video['published']:<12} {video['format']:<7}{vpd:>8}{xmed:>8}{lpk:>11}')
report_lines.append('')
report_lines.append(f'EARLY SIGNALS — less than {MINIMUM_AGE} days old.\nNumbers are NOT settled and are not comparable to anything above.')

report_lines.append(f'  {"TITLE":<34} {"AGE/DAYS":<8}{"VIEWS":>12}{"V/DAY":>12}')

if not early_signals_videos:
    report_lines.append('  (none)')
else:
    for video in early_signals_videos:
        views = cell(video['views'], ',')
        vpd = cell(video['views_per_day'], ',.1f')
        report_lines.append(f'  {truncate_title(strip_emoji(video['title'])):<34} {video['days_old']:>8}{views:>12}{vpd:>12}')

for line in report_lines:
    print(line)

#CSV file

with open(CSV_PATH, 'w', newline='',  encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction='ignore')
    writer.writeheader()
    for video in videos:
        if video['days_old'] <= WINDOW:
            new_video = dict(video)
            new_video['tags'] = ';'.join(new_video['tags'])
            writer.writerow(new_video)

with open(TXT_PATH, 'w', encoding='utf-8') as f:
    f.write('\n'.join(report_lines) + '\n')

