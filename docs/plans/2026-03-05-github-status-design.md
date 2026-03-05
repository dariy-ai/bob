# GitHub Status Monitor — Design

**Date:** 2026-03-05
**Branch:** notifications

## Goal

Add a `/ghstatus` command and background poller to the Telegram bot that monitors `https://www.githubstatus.com/history.rss` for new incidents, with a focus on understanding GitHub Actions outages.

## New Command: `/ghstatus`

Fetches the RSS feed on demand and replies with the 5 most recent incidents (title, date, summary). Useful for manually checking current status.

## Background Poller

- Uses `python-telegram-bot`'s built-in `JobQueue` (`run_repeating`)
- Runs every **5 minutes**
- On each tick: fetch RSS, parse with stdlib `xml.etree.ElementTree`, compare latest `<guid>` against state file
- If new entries found: send notification to every user in `ALLOWED_USERS` (user_id == chat_id for private chats)
- Update state file with new latest GUID

## State Persistence

File: `github_status_state.json`
Format: `{"last_guid": "..."}`
First run seeds silently (no flood).

## Notification Format

```
🔴 GitHub Status Update

Actions: Degraded Performance
Published: Thu, 05 Mar 2026 14:32:00 GMT

Investigating - We are investigating reports...

https://www.githubstatus.com
```

## Dependencies

None new. Uses `requests` (already in requirements.txt) and `xml.etree.ElementTree` (stdlib).

## Changes to bot.py

- Add `github_status` command handler (~30 lines)
- Add `ghstatus_poll` job function (~30 lines)
- Register in `post_init`, `main()`, and help text
