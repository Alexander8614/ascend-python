import requests
import json
import sys
from pathlib import Path
import os
import time 
from datetime import date


#Paths
CACHE_DIR = Path('cache')
RAW_PATH = CACHE_DIR / 'raw_videos.json'
USE_CACHE = False
CACHE_DIR.mkdir(exist_ok=True)

# URL's

CHANNELS_URL = 'https://www.googleapis.com/youtube/v3/channels'
PLAYLIST_ITEMS_URL = 'https://www.googleapis.com/youtube/v3/playlistItems'
VIDEOS_URL = 'https://www.googleapis.com/youtube/v3/videos'

# Function definitions

def duration_to_seconds(iso):
    hours = 0
    minutes = 0
    seconds = 0

    if iso.find('H') > 0:
        hours = iso[2: iso.find('H')]
    if iso.find('M') > 0 and iso.find('H') > 0:
        minutes = iso[iso.find('H') + 1 : iso.find('M')]
    if iso.find ('M') > 0 and  iso.find('H') < 0:
        minutes = iso[2 : iso.find('M')]
    if iso.find('S') > 0 and iso.find('M') > 0:  # H existe o no y M exiten 
        seconds = iso[iso.find('M') + 1 : iso.find('S')]
    if iso.find('S') > 0 and iso.find('H') > 0 and iso.find('M') < 0:  # H exite M no
        seconds = iso[iso.find('H') + 1 : iso.find('S')]
    if iso.find('S') > 0 and iso.find('H') < 0 and iso.find('M') < 0: # H no exite M no existe
        seconds = iso[2: iso.find('S')]

    total_seconds = (int(hours) * 60 * 60) + (int(minutes) * 60) + int(seconds) 

    return total_seconds

def mmss(duration_seconds):
    minutes = duration_seconds // 60
    seconds = duration_seconds % 60
    return f'{minutes}m {seconds}s'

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
                        print(f"""The file has a YOUTUBE_API_KEY line in it, but the API Key part is empty.
Looked in: {Path('.env').resolve()}

It needs a line that looks exactly like this:
    YOUTUBE_API_KEY=your_key_here""")
                        sys.exit(1)
                     
    except FileNotFoundError:
        print(f"""No .env file found.
Looked for: {Path('.env').resolve()}

Create that file with one line in it:
    YOUTUBE_API_KEY=your_key_here

A key comes from the Google Cloud console, under APIs & Services > Credentials.""")
        sys.exit(1)
# the loop ended without returning, so no key line exists    
    print(f"""The file has no YOUTUBE_API_KEY line.
Looked in: {Path('.env').resolve()}

It needs a line that looks exactly like this:
    YOUTUBE_API_KEY=your_key_here""")
    sys.exit(1)

def get_with_retry(url, params):
    for attempt in range(3):
        response = requests.get(url, params=params, timeout=10)
        if response.ok:
            return response
        if response.status_code <= 499:
            print(f'Request failed with status {response.status_code}', file=sys.stderr)
            sys.exit(1)
        time.sleep(2)

    print(f'Server error after 3 attempts: status {response.status_code}', file=sys.stderr)
    sys.exit(1)
#API key

API_KEY = load_api_key()

# ─── Getting the data ───

# Requests

if USE_CACHE:
    with open(RAW_PATH, 'r', encoding='utf-8') as f:
        all_videos = json.load(f)    

else:

    params = {'part': 'contentDetails', 'forHandle': '@mkbhd', 'key': API_KEY}
    response = get_with_retry(CHANNELS_URL, params)
    channel_data = response.json()
    uploads_id = channel_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    all_items = []
    page_token = None
    pages = 0
    while True:
        pages = pages + 1
        if pages > 50:
            print('Stopped after 50 pages — paging is not working')
            break
        params = {'part': 'contentDetails', 'playlistId': uploads_id, 'maxResults': 50, 'pageToken': page_token, 'key': API_KEY}
        response = get_with_retry(PLAYLIST_ITEMS_URL, params)
        playlist_data = response.json()
        all_items.extend(playlist_data['items'])
        page_token = playlist_data.get('nextPageToken')
        print(f'got {len(all_items)} so far, next token: {page_token}')
        if page_token == None:
            break

    print(f'{pages} pages, {len(all_items)} videos')

    video_ids = []
    for item in all_items:
        video_ids.append(item['contentDetails']['videoId'])

    all_videos = []
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        params = {'part': ['contentDetails','statistics', 'snippet'], 'id': batch, 'key': API_KEY}
        response = get_with_retry(VIDEOS_URL, params)
        all_videos.extend(response.json()['items'])

    print(all_videos[0])

    with open(RAW_PATH, 'w', encoding='utf-8') as f:
        json.dump(all_videos, f, indent=2)

# ─── Using the data ───

# Program
videos = []
for item in all_videos:
    video = {}
    video['title'] = item['snippet']['title']
    video['published'] = item['snippet']['publishedAt'][0:10]
    raw_views = item['statistics'].get('viewCount')
    video['views'] = int(raw_views) if raw_views else None
    video['duration_seconds'] = duration_to_seconds(item['contentDetails']['duration'])
    video['duration_mmss'] = mmss(video['duration_seconds'])
    videos.append(video)

print(len(videos))
