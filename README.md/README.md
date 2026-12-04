# umami-daily-uploader

Posts one Umami Daily short a day to YouTube at 01:00 Cairo, from a review queue.

## How it works

- `queue.json` holds the videos waiting to go out, oldest first. Each entry:
  `{"file": "name.mp4", "title": "...", "description": "...", "tags": ["..."]}`
- `.github/workflows/daily.yml` runs at 22:00 UTC (01:00 Cairo). It takes the first
  queue entry, uploads it as a public Short, and moves the entry to `posted.json`.
- `posted.json` is the record of what went out and when. Keep it.
- `.github/workflows/keepalive.yml` makes a monthly commit so GitHub does not
  disable the schedule after 60 days of no repository activity.
- `.github/workflows/watchdog.yml` opens an issue if the daily post stops
  succeeding or is more than 30 hours late.

## Queue policy

One video a day, never a burst. Titles, descriptions and hashtags vary per entry
so the channel does not look like mass-produced filler. Every upload is labelled
as synthetic media in the YouTube metadata.

## Secrets

`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` live in repo secrets only.
Never commit them.
