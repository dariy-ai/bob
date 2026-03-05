# GitHub Status Monitor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a `/ghstatus` command and background poller that monitors `https://www.githubstatus.com/history.rss` and notifies all allowed users on new GitHub incidents.

**Architecture:** A `JobQueue` repeating job (every 5 min) fetches the RSS feed, compares the latest entry GUID against a state file, and sends Telegram DMs to all `ALLOWED_USERS` on new entries. A `/ghstatus` command does a manual on-demand fetch showing the 5 most recent incidents.

**Tech Stack:** `python-telegram-bot==20.8` (JobQueue/APScheduler), `requests==2.31.0` (already installed), `xml.etree.ElementTree` (stdlib), `json` (stdlib)

---

### Task 1: Add imports and state helpers

**Files:**
- Modify: `bot.py` (top of file)

**Step 1: Add `json` import and state helpers**

In `bot.py`, add `import json` to the imports block (after `import os`), then add these two helpers and the RSS URL constant after the `logger = ...` line:

```python
GITHUB_STATUS_RSS = "https://www.githubstatus.com/history.rss"
GITHUB_STATUS_STATE_FILE = "github_status_state.json"


def _load_gh_state() -> dict:
    if os.path.exists(GITHUB_STATUS_STATE_FILE):
        with open(GITHUB_STATUS_STATE_FILE, "r") as f:
            return json.load(f)
    return {"last_guid": None}


def _save_gh_state(state: dict) -> None:
    with open(GITHUB_STATUS_STATE_FILE, "w") as f:
        json.dump(state, f)
```

**Step 2: Verify the file is still syntactically valid**

```bash
cd /home/light/src/bob && source venv/bin/activate && python -c "import bot; print('OK')"
```

Expected: `OK`

**Step 3: Commit**

```bash
git add bot.py
git commit -m "feat: add github status state helpers"
```

---

### Task 2: Add the `/ghstatus` command handler

**Files:**
- Modify: `bot.py` (after `minecraft_stats` function, before `error_handler`)

**Step 1: Add the handler function**

```python
@require_auth
async def github_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show recent GitHub status incidents"""
    import xml.etree.ElementTree as ET
    try:
        resp = requests.get(GITHUB_STATUS_RSS, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        items = root.findall("./channel/item")[:5]

        if not items:
            await update.message.reply_text("✅ No recent GitHub incidents found.")
            return

        msg = "📋 *GitHub Status — Recent Incidents*\n\n"
        for item in items:
            title = (item.findtext("title") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            description = (item.findtext("description") or "").strip()
            if len(description) > 200:
                description = description[:200] + "…"
            msg += f"*{title}*\n_{pub_date}_\n{description}\n\n"

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in github_status command: {e}")
        await update.message.reply_text(f"❌ Error fetching GitHub status: {str(e)}")
```

**Step 2: Verify syntax**

```bash
python -c "import bot; print('OK')"
```

Expected: `OK`

**Step 3: Commit**

```bash
git add bot.py
git commit -m "feat: add /ghstatus command"
```

---

### Task 3: Add the background polling job

**Files:**
- Modify: `bot.py` (after `github_status` handler)

**Step 1: Add the poll job function**

```python
async def ghstatus_poll(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Background job: poll GitHub status RSS and notify on new entries"""
    import xml.etree.ElementTree as ET
    try:
        resp = requests.get(GITHUB_STATUS_RSS, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        items = root.findall("./channel/item")

        if not items:
            return

        latest_guid = (items[0].findtext("guid") or "").strip()
        state = _load_gh_state()
        last_guid = state.get("last_guid")

        if last_guid is None:
            # First run — seed silently
            _save_gh_state({"last_guid": latest_guid})
            logger.info(f"GitHub status poller seeded: {latest_guid}")
            return

        if latest_guid == last_guid:
            return  # Nothing new

        # Collect new items (up to 3, most recent first)
        new_items = []
        for item in items:
            if (item.findtext("guid") or "").strip() == last_guid:
                break
            new_items.append(item)

        for item in new_items[:3]:
            title = (item.findtext("title") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            description = (item.findtext("description") or "").strip()
            link = (item.findtext("link") or "https://www.githubstatus.com").strip()
            if len(description) > 300:
                description = description[:300] + "…"

            msg = (
                f"🔴 *GitHub Status Update*\n\n"
                f"*{title}*\n"
                f"_{pub_date}_\n\n"
                f"{description}\n\n"
                f"{link}"
            )

            for user_id in ALLOWED_USERS:
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=msg,
                        parse_mode="Markdown",
                    )
                except Exception as e:
                    logger.error(f"Failed to notify {user_id} of GitHub status: {e}")

        _save_gh_state({"last_guid": latest_guid})
        logger.info(f"GitHub status: {len(new_items)} new item(s), GUID updated to {latest_guid}")

    except Exception as e:
        logger.error(f"Error in ghstatus_poll: {e}")
```

**Step 2: Verify syntax**

```bash
python -c "import bot; print('OK')"
```

Expected: `OK`

**Step 3: Commit**

```bash
git add bot.py
git commit -m "feat: add github status background poller"
```

---

### Task 4: Register command, job, and update help/menu

**Files:**
- Modify: `bot.py` — `post_init`, `main`, `help_command`

**Step 1: Register the command handler in `main()`**

In the `main()` function, after `application.add_handler(CommandHandler("mcstats", minecraft_stats))`, add:

```python
application.add_handler(CommandHandler("ghstatus", github_status))
```

Then start the background job. Add this line **before** `application.run_polling(...)`:

```python
application.job_queue.run_repeating(ghstatus_poll, interval=300, first=10)
```

**Step 2: Add to `post_init` bot menu**

In the `post_init` commands list, add:

```python
BotCommand("ghstatus", "GitHub status & incidents"),
```

**Step 3: Add to help text**

In `help_command`, add a new section after the Minecraft block:

```python
"*GitHub:*\n"
"/ghstatus - Recent GitHub incidents & Actions status\n\n"
```

**Step 4: Verify syntax one final time**

```bash
python -c "import bot; print('OK')"
```

Expected: `OK`

**Step 5: Commit**

```bash
git add bot.py
git commit -m "feat: wire up ghstatus command, poller, and help menu"
```

---

### Task 5: Manual smoke test

**Step 1: Start the bot**

```bash
source venv/bin/activate && python bot.py
```

Watch for log line: `GitHub status poller seeded: <some-guid>` — this confirms the first-run seed worked.

**Step 2: Test the `/ghstatus` command**

Send `/ghstatus` to the bot in Telegram. Expected: a message listing 5 recent incidents with titles, dates, and descriptions.

**Step 3: Test the poller fires**

Delete `github_status_state.json` to reset state, restart the bot, then manually edit `github_status_state.json` and set `last_guid` to a GUID from an **older** entry (second or third item in the feed). Wait up to 10 seconds for the first poll tick. Expected: you receive a notification about the newest incident.

**Step 4: Verify no duplicate notifications**

After step 3, wait another 5 minutes. You should receive no additional notifications since the GUID hasn't changed.
