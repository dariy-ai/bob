#!/usr/bin/env python3
"""
Private Telegram Bot for Server Management
A full-featured bot with access control, system monitoring, and remote management capabilities.
"""

import asyncio
import html
import json
import logging
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from functools import wraps
from typing import List, Set

import psutil
import requests
from dotenv import load_dotenv
from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# Load environment variables
load_dotenv()

# Configuration
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USERS: Set[int] = (
    set(map(int, os.getenv("ALLOWED_USERS", "").split(",")))
    if os.getenv("ALLOWED_USERS")
    else set()
)
ADMIN_USERS: Set[int] = (
    set(map(int, os.getenv("ADMIN_USERS", "").split(",")))
    if os.getenv("ADMIN_USERS")
    else set()
)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, LOG_LEVEL),
    handlers=[logging.FileHandler("bot.log"), logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

GITHUB_STATUS_RSS = "https://www.githubstatus.com/history.rss"
GITHUB_STATUS_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "github_status_state.json")


def _load_gh_state() -> dict:
    if os.path.exists(GITHUB_STATUS_STATE_FILE):
        try:
            with open(GITHUB_STATUS_STATE_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Could not read GitHub state file, resetting: {e}")
    return {"last_guid": None}


def _save_gh_state(state: dict) -> None:
    try:
        with open(GITHUB_STATUS_STATE_FILE, "w") as f:
            json.dump(state, f)
    except OSError as e:
        logger.error(f"Could not write GitHub state file: {e}")


def _strip_html(text: str) -> str:
    """Strip HTML tags and unescape HTML entities."""
    text = re.sub(r'<[^>]+>', '', text)
    return html.unescape(text).strip()


def _escape_md(text: str) -> str:
    """Strip Telegram Markdown v1 special characters from external content."""
    for ch in ("*", "_", "`", "["):
        text = text.replace(ch, "")
    return text


# Decorators for access control
def require_auth(func):
    """Require user to be in allowed users list"""

    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        username = update.effective_user.username or "Unknown"

        if not ALLOWED_USERS or user_id not in ALLOWED_USERS:
            logger.warning(f"Unauthorized access attempt by {username} (ID: {user_id})")
            await update.message.reply_text(
                "⛔ Access Denied\n\n"
                f"Your user ID: `{user_id}`\n"
                "Contact the bot administrator to get access.",
                parse_mode="Markdown",
            )
            return

        logger.info(f"Command {func.__name__} executed by {username} (ID: {user_id})")
        return await func(update, context)

    return wrapper


def require_admin(func):
    """Require user to be in admin users list"""

    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        username = update.effective_user.username or "Unknown"

        if not ADMIN_USERS or user_id not in ADMIN_USERS:
            logger.warning(
                f"Unauthorized admin access attempt by {username} (ID: {user_id})"
            )
            await update.message.reply_text(
                "⛔ Admin Access Required\n\n"
                "This command requires administrator privileges."
            )
            return

        logger.info(
            f"Admin command {func.__name__} executed by {username} (ID: {user_id})"
        )
        return await func(update, context)

    return wrapper


# Command Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command - shows welcome message"""
    user_id = update.effective_user.id
    username = update.effective_user.username or "Unknown"

    welcome_msg = (
        f"👋 Welcome to the Private Server Bot!\n\n"
        f"User: {username}\n"
        f"Your ID: `{user_id}`\n\n"
        f"Use /help to see available commands."
    )

    if ALLOWED_USERS and user_id in ALLOWED_USERS:
        welcome_msg += "\n\n✅ You have access to this bot."
    else:
        welcome_msg += "\n\n⛔ You don't have access. Contact the administrator."

    await update.message.reply_text(welcome_msg, parse_mode="Markdown")


@require_auth
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help message with available commands"""
    user_id = update.effective_user.id
    is_admin = user_id in ADMIN_USERS

    help_text = (
        "📚 *Available Commands*\n\n"
        "*System Monitoring:*\n"
        "/status - Show system status\n"
        "/cpu - CPU usage information\n"
        "/memory - Memory usage information\n"
        "/uptime - System uptime\n\n"
        # "/disk - Disk usage information\n"
        # "/processes - List running processes\n"
        # "*System Management:*\n"
        # "/exec `command` - Execute shell command\n"
        # "/kill `pid` - Kill process by PID\n\n"
        # "*File Operations:*\n"
        # "/ls `path` - List directory contents\n"
        # "/cat `file` - Show file contents\n"
        # "/download `file` - Download file\n\n"
        "*Minecraft:*\n"
        "/mcstats [server] [days] - Show Minecraft server stats\n"
        "  Examples:\n"
        "  /mcstats - All servers, last 30 days\n"
        "  /mcstats 7 - All servers, last 7 days\n"
        "  /mcstats creative - Creative server, last 30 days\n"
        "  /mcstats survival 14 - Survival server, last 14 days\n\n"
        "*GitHub:*\n"
        "/ghstatus - Recent GitHub incidents & Actions status\n\n"
        "*Bot Management:*\n"
        "/help - Show this help message\n"
        "/ping - Check bot responsiveness\n"
        "/myid - Show your user ID\n"
    )

    if is_admin:
        help_text += (
            "\n*Admin Commands:*\n"
            # "/adduser `user_id` - Add user to allowed list\n"
            # "/removeuser `user_id` - Remove user from allowed list\n"
            # "/listusers - List all allowed users\n"
            "/restart - Restart the bot\n"
        )

    await update.message.reply_text(help_text, parse_mode="Markdown")


@require_auth
async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Simple ping command to check bot responsiveness"""
    start_time = datetime.now()
    message = await update.message.reply_text("🏓 Pong!")
    end_time = datetime.now()
    latency = (end_time - start_time).total_seconds() * 1000
    await message.edit_text(f"🏓 Pong!\nLatency: {latency:.2f}ms")


@require_auth
async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's Telegram ID"""
    user_id = update.effective_user.id
    username = update.effective_user.username or "Unknown"
    is_admin = user_id in ADMIN_USERS

    msg = (
        f"👤 *Your Information*\n\n"
        f"Username: @{username}\n"
        f"User ID: `{user_id}`\n"
        f"Admin: {'✅ Yes' if is_admin else '❌ No'}"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


@require_auth
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show comprehensive system status"""
    try:
        # CPU
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()

        # Memory
        mem = psutil.virtual_memory()
        mem_total = mem.total / (1024**3)
        mem_used = mem.used / (1024**3)
        mem_percent = mem.percent

        # Disk
        disk = psutil.disk_usage("/")
        disk_total = disk.total / (1024**3)
        disk_used = disk.used / (1024**3)
        disk_percent = disk.percent

        # Uptime
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time

        status_msg = (
            f"📊 *System Status*\n\n"
            f"*CPU:* {cpu_percent}% ({cpu_count} cores)\n"
            f"*Memory:* {mem_used:.1f}GB / {mem_total:.1f}GB ({mem_percent}%)\n"
            f"*Disk:* {disk_used:.1f}GB / {disk_total:.1f}GB ({disk_percent}%)\n"
            f"*Uptime:* {uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds // 60) % 60}m\n"
        )

        await update.message.reply_text(status_msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in status command: {e}")
        await update.message.reply_text(f"❌ Error getting status: {str(e)}")


@require_auth
async def cpu_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show detailed CPU information"""
    try:
        cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
        cpu_freq = psutil.cpu_freq()
        cpu_count_physical = psutil.cpu_count(logical=False)
        cpu_count_logical = psutil.cpu_count(logical=True)

        msg = f"🖥️ *CPU Information*\n\n"
        msg += f"*Physical Cores:* {cpu_count_physical}\n"
        msg += f"*Logical Cores:* {cpu_count_logical}\n"
        if cpu_freq:
            msg += f"*Frequency:* {cpu_freq.current:.2f}MHz\n"
        msg += f"\n*Per-Core Usage:*\n"
        for i, percent in enumerate(cpu_percent):
            msg += f"Core {i}: {percent}%\n"

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in cpu_info command: {e}")
        await update.message.reply_text(f"❌ Error getting CPU info: {str(e)}")


@require_auth
async def memory_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show detailed memory information"""
    try:
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        msg = (
            f"💾 *Memory Information*\n\n"
            f"*RAM:*\n"
            f"Total: {mem.total / (1024**3):.2f}GB\n"
            f"Used: {mem.used / (1024**3):.2f}GB\n"
            f"Available: {mem.available / (1024**3):.2f}GB\n"
            f"Usage: {mem.percent}%\n\n"
            f"*SWAP:*\n"
            f"Total: {swap.total / (1024**3):.2f}GB\n"
            f"Used: {swap.used / (1024**3):.2f}GB\n"
            f"Usage: {swap.percent}%\n"
        )

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in memory_info command: {e}")
        await update.message.reply_text(f"❌ Error getting memory info: {str(e)}")

    # @require_auth
    # async def disk_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    #     """Show detailed disk information"""
    #     try:
    #         partitions = psutil.disk_partitions()
    #         msg = "💿 *Disk Information*\n\n"

    #         for partition in partitions:
    #             try:
    #                 usage = psutil.disk_usage(partition.mountpoint)
    #                 msg += f"*{partition.mountpoint}*\n"
    #                 msg += f"Device: {partition.device}\n"
    #                 msg += f"Type: {partition.fstype}\n"
    #                 msg += f"Total: {usage.total / (1024**3):.2f}GB\n"
    #                 msg += f"Used: {usage.used / (1024**3):.2f}GB\n"
    #                 msg += f"Free: {usage.free / (1024**3):.2f}GB\n"
    #                 msg += f"Usage: {usage.percent}%\n\n"
    #             except PermissionError:
    #                 continue

    #         await update.message.reply_text(msg, parse_mode="Markdown")
    #     except Exception as e:
    #         logger.error(f"Error in disk_info command: {e}")
    #         await update.message.reply_text(f"❌ Error getting disk info: {str(e)}")

    # @require_auth
    # async def processes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show top processes by CPU and memory usage"""
    try:
        processes_list = []
        for proc in psutil.process_iter(
            ["pid", "name", "cpu_percent", "memory_percent"]
        ):
            try:
                processes_list.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        # Sort by CPU usage
        processes_list.sort(key=lambda x: x["cpu_percent"] or 0, reverse=True)

        msg = "⚙️ *Top Processes (by CPU)*\n\n"
        for proc in processes_list[:10]:
            msg += f"`{proc['pid']:6d}` {proc['name'][:20]:20s} CPU:{proc['cpu_percent'] or 0:5.1f}% MEM:{proc['memory_percent'] or 0:5.1f}%\n"

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in processes command: {e}")
        await update.message.reply_text(f"❌ Error getting processes: {str(e)}")


@require_auth
async def uptime_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show system uptime"""
    try:
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time

        msg = (
            f"⏰ *System Uptime*\n\n"
            f"Boot Time: {boot_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Uptime: {uptime.days} days, {uptime.seconds // 3600} hours, {(uptime.seconds // 60) % 60} minutes\n"
        )

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in uptime_info command: {e}")
        await update.message.reply_text(f"❌ Error getting uptime: {str(e)}")

    # @require_auth
    # async def execute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Execute shell command"""
    if not context.args:
        await update.message.reply_text("Usage: /exec `command`", parse_mode="Markdown")
        return

    command = " ".join(context.args)

    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )

        output = result.stdout if result.stdout else result.stderr
        if not output:
            output = "Command executed successfully (no output)"

        # Truncate long output
        if len(output) > 4000:
            output = output[:4000] + "\n\n... (truncated)"

        await update.message.reply_text(
            f"💻 *Command:* `{command}`\n\n```\n{output}\n```", parse_mode="Markdown"
        )
    except subprocess.TimeoutExpired:
        await update.message.reply_text("❌ Command timed out (30s limit)")
    except Exception as e:
        logger.error(f"Error executing command: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")

    # @require_auth
    # async def kill_process(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kill process by PID"""
    if not context.args:
        await update.message.reply_text("Usage: /kill `pid`", parse_mode="Markdown")
        return

    try:
        pid = int(context.args[0])
        proc = psutil.Process(pid)
        proc_name = proc.name()
        proc.terminate()

        await update.message.reply_text(
            f"✅ Process killed\n\nPID: {pid}\nName: {proc_name}"
        )
    except ValueError:
        await update.message.reply_text("❌ Invalid PID (must be a number)")
    except psutil.NoSuchProcess:
        await update.message.reply_text("❌ Process not found")
    except psutil.AccessDenied:
        await update.message.reply_text("❌ Access denied (insufficient permissions)")
    except Exception as e:
        logger.error(f"Error killing process: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")

    # @require_auth
    # async def list_directory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List directory contents"""
    path = context.args[0] if context.args else "."

    try:
        result = subprocess.run(
            ["ls", "-lah", path], capture_output=True, text=True, timeout=10
        )

        output = result.stdout if result.stdout else result.stderr
        if len(output) > 4000:
            output = output[:4000] + "\n\n... (truncated)"

        await update.message.reply_text(
            f"📁 *Directory: {path}*\n\n```\n{output}\n```", parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Error listing directory: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")

    # @require_auth
    # async def cat_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show file contents"""
    if not context.args:
        await update.message.reply_text(
            "Usage: /cat `file_path`", parse_mode="Markdown"
        )
        return

    file_path = " ".join(context.args)

    try:
        with open(file_path, "r") as f:
            content = f.read(4000)  # Read first 4000 chars

        await update.message.reply_text(
            f"📄 *File: {file_path}*\n\n```\n{content}\n```", parse_mode="Markdown"
        )
    except FileNotFoundError:
        await update.message.reply_text("❌ File not found")
    except PermissionError:
        await update.message.reply_text("❌ Permission denied")
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)}")


@require_auth
async def test_error(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Test command that always fails - for testing error handling"""
    try:
        # This will cause a division by zero error
        result = 1 / 0
        await update.message.reply_text(f"Result: {result}")
    except Exception as e:
        logger.error(f"Error in test_error command: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Something went wrong. Check the logs for details."
        )


@require_auth
async def minecraft_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show Minecraft server statistics"""
    status_msg = None
    try:
        # Parse arguments: /mcstats [server] [days]
        server = None
        days = 30

        if context.args:
            # First arg could be server name or days
            try:
                days = int(context.args[0])
            except ValueError:
                # It's a server name
                server = context.args[0]
                if len(context.args) > 1:
                    try:
                        days = int(context.args[1])
                    except ValueError:
                        await update.message.reply_text(
                            "❌ Invalid days argument. Usage: /mcstats [server] [days]"
                        )
                        return

        # Send "generating..." message
        status_msg = await update.message.reply_text("⏳ Generating Minecraft stats...")

        # Build command
        script_path = "/home/light/src/lab/scripts/minecraft-stats.py"
        cmd = [script_path]

        if server:
            cmd.append(server)
        cmd.append(str(days))

        # Execute the script with proper PATH that includes podman
        env = os.environ.copy()
        env["PATH"] = "/usr/local/bin:/usr/bin:/bin:" + env.get("PATH", "")

        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, env=env
        )

        output = result.stdout if result.stdout else result.stderr

        if result.returncode != 0:
            logger.error(
                f"Minecraft stats script failed with return code {result.returncode}"
            )
            logger.error(f"Script output: {output}")
            await status_msg.edit_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
            return

        if not output or output.strip() == "":
            await status_msg.edit_text("📊 No Minecraft statistics available")
            return

        # Send the formatted output
        await status_msg.edit_text(output, parse_mode="Markdown")

    except subprocess.TimeoutExpired:
        logger.error("Minecraft stats script timed out after 30 seconds")
        if status_msg:
            await status_msg.edit_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
        else:
            await update.message.reply_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
    except FileNotFoundError as e:
        logger.error(f"Minecraft stats script not found: {e}")
        if status_msg:
            await status_msg.edit_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
        else:
            await update.message.reply_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
    except Exception as e:
        logger.error(f"Error in minecraft_stats command: {e}", exc_info=True)
        if status_msg:
            await status_msg.edit_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )
        else:
            await update.message.reply_text(
                "❌ Something went wrong generating stats. Check the logs for details."
            )


@require_auth
async def github_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show recent GitHub status incidents"""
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
            title = _escape_md((item.findtext("title") or "").strip())
            pub_date = _escape_md((item.findtext("pubDate") or "").strip())
            description = _escape_md(_strip_html(item.findtext("description") or ""))
            link = (item.findtext("link") or "").strip()
            if len(description) > 200:
                description = description[:200] + "…"
            msg += f"*{title}*\n_{pub_date}_\n{description}"
            if link:
                msg += f"\n{link}"
            msg += "\n\n"

        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in github_status command: {e}")
        await update.message.reply_text(f"❌ Error fetching GitHub status: {str(e)}")


async def ghstatus_poll(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Background job: poll GitHub status RSS and notify on new entries"""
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
            title = _escape_md((item.findtext("title") or "").strip())
            pub_date = _escape_md((item.findtext("pubDate") or "").strip())
            description = _escape_md(_strip_html(item.findtext("description") or ""))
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


# @require_auth
# async def download_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     """Download file"""
#     if not context.args:
#         await update.message.reply_text(
#             "Usage: /download `file_path`", parse_mode="Markdown"
#         )
#         return

#     file_path = " ".join(context.args)

#     try:
#         file_size = os.path.getsize(file_path)
#         max_size = MAX_FILE_SIZE_MB * 1024 * 1024

#         if file_size > max_size:
#             await update.message.reply_text(
#                 f"❌ File too large ({file_size / (1024**2):.2f}MB)\n"
#                 f"Maximum allowed: {MAX_FILE_SIZE_MB}MB"
#             )
#             return

#         await update.message.reply_document(
#             document=open(file_path, "rb"), filename=os.path.basename(file_path)
#         )
#     except FileNotFoundError:
#         await update.message.reply_text("❌ File not found")
#     except PermissionError:
#         await update.message.reply_text("❌ Permission denied")
#     except Exception as e:
#         logger.error(f"Error downloading file: {e}")
#         await update.message.reply_text(f"❌ Error: {str(e)}")


# @require_admin
# async def add_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     """Add user to allowed list (admin only)"""
#     if not context.args:
#         await update.message.reply_text(
#             "Usage: /adduser `user_id`", parse_mode="Markdown"
#         )
#         return

#     try:
#         user_id = int(context.args[0])
#         ALLOWED_USERS.add(user_id)
#         await update.message.reply_text(f"✅ User {user_id} added to allowed list")
#         logger.info(
#             f"User {user_id} added to allowed list by {update.effective_user.id}"
#         )
#     except ValueError:
#         await update.message.reply_text("❌ Invalid user ID (must be a number)")


# @require_admin
# async def remove_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     """Remove user from allowed list (admin only)"""
#     if not context.args:
#         await update.message.reply_text(
#             "Usage: /removeuser `user_id`", parse_mode="Markdown"
#         )
#         return

#     try:
#         user_id = int(context.args[0])
#         if user_id in ALLOWED_USERS:
#             ALLOWED_USERS.remove(user_id)
#             await update.message.reply_text(
#                 f"✅ User {user_id} removed from allowed list"
#             )
#             logger.info(
#                 f"User {user_id} removed from allowed list by {update.effective_user.id}"
#             )
#         else:
#             await update.message.reply_text("❌ User not in allowed list")
#     except ValueError:
#         await update.message.reply_text("❌ Invalid user ID (must be a number)")


# @require_admin
# async def list_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     """List all allowed users (admin only)"""
#     if not ALLOWED_USERS:
#         await update.message.reply_text("No users in allowed list")
#         return

#     msg = "👥 *Allowed Users*\n\n"
#     for user_id in sorted(ALLOWED_USERS):
#         is_admin = "👑" if user_id in ADMIN_USERS else ""
#         msg += f"{is_admin} `{user_id}`\n"

#     await update.message.reply_text(msg, parse_mode="Markdown")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Update {update} caused error {context.error}")

    if update and update.effective_message:
        await update.effective_message.reply_text(
            f"❌ An error occurred: {str(context.error)}"
        )


async def post_init(application: Application):
    """Set bot commands in Telegram UI"""
    commands = [
        BotCommand("start", "Start the bot"),
        BotCommand("help", "Show help message"),
        BotCommand("status", "System status"),
        BotCommand("cpu", "CPU information"),
        BotCommand("memory", "Memory information"),
        # BotCommand("disk", "Disk information"),
        # BotCommand("processes", "Running processes"),
        BotCommand("uptime", "System uptime"),
        BotCommand("testerror", "Test error handling"),
        BotCommand("mcstats", "Minecraft server statistics"),
        BotCommand("ping", "Check bot responsiveness"),
        BotCommand("myid", "Show your user ID"),
        BotCommand("ghstatus", "GitHub status & incidents"),
        # BotCommand("exec", "Execute command"),
        # BotCommand("ls", "List directory"),
        # BotCommand("cat", "Show file contents"),
        # BotCommand("download", "Download file"),
    ]

    await application.bot.set_my_commands(commands)


def main():
    """Start the bot"""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set in environment")
        print("ERROR: Please set TELEGRAM_BOT_TOKEN in .env file")
        sys.exit(1)

    if not ALLOWED_USERS:
        logger.warning("No allowed users configured. Bot will reject all requests.")
        print("WARNING: No ALLOWED_USERS configured in .env file")
        print("Add your user ID to ALLOWED_USERS after finding it with /start command")

    # Create application
    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("ping", ping))
    application.add_handler(CommandHandler("myid", myid))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("cpu", cpu_info))
    application.add_handler(CommandHandler("memory", memory_info))
    # application.add_handler(CommandHandler("disk", disk_info))
    # application.add_handler(CommandHandler("processes", processes))
    application.add_handler(CommandHandler("uptime", uptime_info))
    application.add_handler(CommandHandler("testerror", test_error))
    application.add_handler(CommandHandler("mcstats", minecraft_stats))
    application.add_handler(CommandHandler("ghstatus", github_status))
    # application.add_handler(CommandHandler("exec", execute_command))
    # application.add_handler(CommandHandler("kill", kill_process))
    # application.add_handler(CommandHandler("ls", list_directory))
    # application.add_handler(CommandHandler("cat", cat_file))
    # application.add_handler(CommandHandler("download", download_file))
    # application.add_handler(CommandHandler("adduser", add_user))
    # application.add_handler(CommandHandler("removeuser", remove_user))
    # application.add_handler(CommandHandler("listusers", list_users))

    # Error handler
    application.add_error_handler(error_handler)

    # Start bot
    logger.info("Starting bot...")
    print("🤖 Bot is starting...")
    # print(f"📊 Allowed users: {len(ALLOWED_USERS)}")
    # print(f"👑 Admin users: {len(ADMIN_USERS)}")

    application.job_queue.run_repeating(ghstatus_poll, interval=300, first=10)

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
