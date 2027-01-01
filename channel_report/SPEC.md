# channel_report.py — SPEC

Written 12 December 2026, before building.
This is the contract. If the program does something not written here, that is a change of plan, not a detail.

---

## 1. The one sentence

> **What's working on an established channel in this niche, so I know what to make.**

A benchmark report on someone else's public YouTube data. Not a report on our own channel — ours has too few videos to show a pattern.

Everything below serves this sentence. If a feature doesn't help answer it, it doesn't go in.

---

## 2. Inputs

| input | default | why it's an input |
|---|---|---|
| channel handle | *required* | run it on any channel; compare several by running it several times |
| window (days) | 90 | "what's working **now**" — the answer may differ at 30 vs 90 days |
| minimum age (days) | 7 | younger videos are still climbing and can't be compared fairly |
| breakout multiple | 3 | how far above normal counts as a breakout |

No input files. Everything comes from the API.

---

## 3. What it measures

**Views per day** = `views ÷ days since published`

Raw view counts favour old videos, which have had years to accumulate. Views per day makes videos of different ages comparable.

**Engagement:**
- `likes per 1,000 views` = `likes ÷ views × 1000`
- `comments per 1,000 views` = `comments ÷ views × 1000`

Views say the thumbnail worked. Likes say the video worked. The gap between them is the most useful thing in the report.

**Format buckets** (by duration):

| bucket | length |
|---|---|
| Short | under 60s |
| Mid | 1–10 min |
| Long | over 10 min |

**Baseline** = the **median** views per day, within the window, **per format**.

Median, not average: one viral video drags an average above every normal video, so the average would be moved by exactly the outliers we're trying to find. The median isn't.

**Breakout** = views per day at or above `breakout multiple × the median for its own format`.

Compare Shorts to Shorts. Shorts and long videos have completely different view patterns.

---

## 4. The printed report

```
CHANNEL: @handle  (Channel Title)
WINDOW:  published 7 to 90 days ago
VIDEOS:  48 analysed · 12 too recent · 3 excluded (no view count)

BASELINE — typical views per day, by format
  FORMAT     COUNT   MEDIAN V/DAY   MEDIAN LIKES/1K
  Short         18          4,210              38.2
  Mid            9          2,870              41.0
  Long          21          6,330              29.5

BREAKOUTS — 3x or more above their format's median
  TITLE                              PUBLISHED    FORMAT   V/DAY    xMED   LIKES/1K
  Is Motorola... Back?               2026-12-06   Long    120,500    19.0       12.4
  ...
  (none)  ← if there are none

BY FORMAT — where the effort pays
  FORMAT     COUNT   MEDIAN V/DAY   BREAKOUTS   MEDIAN LIKES/1K
  Short         18          4,210           2              38.2
  ...

EARLY SIGNALS — published in the last 7 days. Numbers are NOT settled
and are not comparable to anything above.
  TITLE                              AGE      VIEWS      V/DAY
  10Gbps!                            3 days   1,558,428  519,476
```

**Sort orders:** breakouts by `xMED` descending. Early signals by age ascending (newest first). Format tables in bucket order: Short, Mid, Long.

**Titles** truncated to 34 characters with `…` if longer.

---

## 5. The files

```
channel_report/
├── channel_report.py
├── SPEC.md
├── README.md
├── .env                 ignored
├── cache/               ignored — raw API responses
└── output/              ignored — report.txt, videos.csv
```

**`output/report.txt`** — exactly what was printed to the terminal.

**`output/videos.csv`** — one row per analysed video. **This is the interface** between this program and any viewer built later, so the columns are a contract:

```
title, video_id, published, days_old, duration_seconds, duration_mmss,
format, views, views_per_day, likes, comments, likes_per_1k,
comments_per_1k, times_median, is_breakout, tags
```

`tags` is a semicolon-joined string, empty when the video has none.

No JSON output — nothing reads it.

---

## 6. The rules — unusable records

A video is **skipped and counted**, never skipped silently:

| problem | why it happens |
|---|---|
| no `viewCount` | creator hid the count. ~7 in 1,870 on MKBHD |
| no `statistics` block | private or removed video |
| duration can't be parsed | live streams return `P0D` with no time part |
| missing title or publish date | rare, but one missing key would crash the loop |

Every skip increments a counter, and the counts appear in the report header. The denominator must never silently change.

**Give-up threshold:** if more than **50%** of records fail, stop with an error. That many failures means the parsing is wrong, not the data, and carrying on would produce confident nonsense.

**Optional fields that are absent, not errors:** `likeCount`, `commentCount`, `tags`. Record as empty, don't skip the video, don't include it in medians for that measure.

---

## 7. The failures

**Already built in `youtube_probe.py`, carried over:**

| failure | behaviour |
|---|---|
| no `.env` | message saying where it looked and what to put in it, exit 1 |
| no `YOUTUBE_API_KEY` line | message, exit 1 |
| key present but empty | message, exit 1 |
| network hangs | 10 second timeout |
| 5xx | retry 3 times, 2 second pause, then stop |
| 4xx | stop immediately — retrying a bad request changes nothing |

**New for this program:**

| failure | behaviour |
|---|---|
| **handle doesn't exist** | 200 with no `items`. Print: *No channel found for @handle. Check the spelling.* Exit 1. |
| **channel has no videos** | valid result, not an error — print the empty report |
| **no videos in the window** | valid result — see section 8 |
| **quota exhausted** | 403 with a quota message. Print: *YouTube refused the request: daily quota exhausted. It resets at midnight Pacific time.* Exit 1. |

**Plain messages, not tracebacks**, for anything a person would reasonably hit. Two reasons: a traceback is unreadable to anyone not debugging, and **the traceback contains the API key in the URL.**

Tracebacks stay for genuine bugs, where the line number is what you want.

**Never print the key.** Not in errors, not in logs, not in debug lines.

---

## 8. The empty case

When nothing falls in the window, the output keeps its shape:

- every section header prints
- each section says `(no videos in this window)`
- the CSV is written with its header row and no data rows
- **exit 0** — nothing went wrong, the honest answer is "nothing published in that period"

A reader must be able to tell "zero results" from "the program broke" at a glance.

---

## 9. Known holes — deliberate, not forgotten

- **Public data only.** No watch time, retention, click-through, demographics or revenue. Those need the YouTube **Analytics** API and the channel owner's authorisation. A separate project.
- **No trend detection.** The API gives today's totals, not history, so the program can't see something accelerating. Real velocity needs stored snapshots over repeated runs. A separate project.
- **Early signals are not measured**, only listed. Videos under 7 days old are shown with a warning and compared to nothing.
- **Tag grouping is partial.** Roughly half of videos have tags; the rest have none. Any tag-based grouping covers only part of the library and must say so.
- **No topic analysis beyond tags.** Can't say "tutorials beat hauls" from titles alone without guessing.
- **No viewer.** Terminal and CSV only. Presentation is a separate project.
- **One channel per run.** Comparing channels means running it several times.
- **Excel is the stopgap** for showing Stefany the data until the viewer is built.

---

## 10. Build order

Not a decision, but the order matters:

1. Fetch and cache (adapt from `youtube_probe.py`)
2. The per-video fields and the maths
3. The printed report
4. The CSV
5. Failure handling
6. README

**Get the numbers right while fresh.** A beautifully formatted report with wrong numbers is worse than an ugly one with right numbers.
