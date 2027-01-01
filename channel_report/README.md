# channel_report

Benchmarks a YouTube channel: what's working there now, so you know what to make.

Reads a channel's public data from the YouTube Data API v3 and prints a report —
typical views per day by format, which videos broke out, and which are too new to judge.

## What you need

- Python 3.12 or newer
- `requests` (`pip install requests`)
- A YouTube Data API v3 key

## Setup

Put your key in a file called `.env` in this folder:

```
YOUTUBE_API_KEY=your_key_here
```

`.env` is in `.gitignore` and must never be committed.

## Running it

```
python channel_report.py
```

It asks for a channel handle, including the `@`.

## Settings

At the top of `channel_report.py`:

| setting | default | what it does |
|---|---|---|
| `WINDOW` | 90 | how many days back to analyse |
| `MINIMUM_AGE` | 7 | videos younger than this aren't comparable |
| `BREAKOUT_MULTIPLE` | 3 | how far above the median counts as a breakout |

| `USE_CACHE` | True | reuse the last fetch instead of calling the API |

| `USE_CACHE` | `False` | reuse the last fetch instead of calling the API |

The first run has to fetch — there is no cache yet. After that, set
`USE_CACHE = True` to reuse `cache/raw_api_data.json`: instant, and it costs no
quota. Set it back to `False` when you want fresh numbers.

## What it produces

| file | what's in it |
|---|---|
| `output/report.txt` | the report, exactly as printed |
| `output/videos.csv` | one row per video in the window, 17 columns |
| `cache/raw_api_data.json` | the raw API responses from the last fetch |

`cache/` and `output/` are ignored by Git.

## Why it works the way it does

See `SPEC.md` — the decisions, the rules for unusable records, and the known gaps.

## What it does not do

- **No retention, watch time, click-through rate or audience data.** Those come
  from the YouTube Analytics API and need OAuth as the channel owner. This uses
  the public Data API with a key, so it sees only what any visitor sees: views,
  likes, comments, duration, dates and tags.

- **Views per day is better than raw views, but it is not age-neutral.** Most of
  a video's views arrive in its first days. Dividing lifetime views by lifetime
  days understates that early burst, so a 10-day-old video still has an
  advantage over an 85-day-old one inside the same window.

- **The format bands are duration only.** Under 60 seconds is "short", under 10
  minutes is "mid", anything longer is "long". A Short and a 55-second ordinary
  upload are treated as the same thing.

- **A median needs enough videos to mean anything.** With two or three videos in
  a format band inside the window, the baseline is an accident rather than a
  typical value. No minimum count is enforced and nothing warns you.

- **Likes and comments can be switched off by the channel.** When they are,
  those columns come back empty and the likes-per-1k baseline for that format
  is meaningless rather than zero.

- **Only YouTube, and only inside the window.** Nothing from Instagram, where
  more of the content actually is. A video that performed brilliantly two years
  ago is invisible.

- **Tags are collected but never analysed.** They reach the CSV and stop there.

