# Private Telegram Bot

A full-featured private Telegram bot for server management and monitoring, built with Python.

## Features

### Access Control
- Whitelist-based user authentication
- Admin role system for privileged commands
- User ID-based authorization
- Real-time access control management

### System Monitoring
- **System Status**: Comprehensive overview (CPU, memory, disk, uptime)
- **CPU Information**: Per-core usage, frequency, core count
- **Memory Information**: RAM and SWAP usage statistics
- **Disk Information**: Multi-partition disk usage
- **Process Monitoring**: Top processes by CPU/memory usage
- **Uptime Tracking**: System boot time and uptime

### System Management
- **Command Execution**: Execute shell commands remotely
- **Process Management**: Kill processes by PID
- **Directory Listing**: Browse filesystem
- **File Operations**: View file contents, download files

### Bot Features
- Comprehensive help system
- Ping/latency testing
- User ID lookup
- Error handling and logging
- Auto-complete command menu

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))

### Quick Setup

1. **Clone or navigate to the repository**
```bash
cd /home/light/src/bob
```

2. **Run the installation script**
```bash
chmod +x install.sh
./install.sh
```

3. **Configure the bot**

Edit the `.env` file with your settings:
```bash
nano .env
```

Required settings:
- `TELEGRAM_BOT_TOKEN`: Your bot token from BotFather
- `ALLOWED_USERS`: Comma-separated list of allowed user IDs
- `ADMIN_USERS`: Comma-separated list of admin user IDs

### Getting Your User ID

1. Temporarily leave `ALLOWED_USERS` empty
2. Start the bot
3. Send `/start` to the bot
4. The bot will show your user ID
5. Add your user ID to `.env`
6. Restart the bot

### Manual Installation

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

## Usage

### Running the Bot

```bash
# Activate virtual environment
source venv/bin/activate

# Start the bot
./bot.py
```

Or:
```bash
python3 bot.py
```

### Running as a Service

To run the bot as a systemd service:

1. **Copy the service file**
```bash
sudo cp systemd-service.example /etc/systemd/system/telegram-bot.service
```

2. **Edit the service file** (update paths and user if needed)
```bash
sudo nano /etc/systemd/system/telegram-bot.service
```

3. **Enable and start the service**
```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
```

4. **Check status**
```bash
sudo systemctl status telegram-bot
```

5. **View logs**
```bash
sudo journalctl -u telegram-bot -f
```

## Commands

### General Commands
- `/start` - Welcome message and access check
- `/help` - Show all available commands
- `/ping` - Check bot responsiveness
- `/myid` - Show your user ID and permissions

### System Monitoring
- `/status` - Comprehensive system status
- `/cpu` - Detailed CPU information
- `/memory` - Memory and SWAP usage
- `/disk` - Disk usage for all partitions
- `/processes` - Top 10 processes by CPU usage
- `/uptime` - System uptime information

### System Management
- `/exec <command>` - Execute shell command
- `/kill <pid>` - Terminate process by PID
- `/ls [path]` - List directory contents
- `/cat <file>` - Display file contents
- `/download <file>` - Download file (max 50MB)

### Admin Commands
- `/adduser <user_id>` - Add user to whitelist
- `/removeuser <user_id>` - Remove user from whitelist
- `/listusers` - Show all allowed users

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `TELEGRAM_BOT_TOKEN` | Bot token from BotFather | Required |
| `TELEGRAM_CHAT_ID` | Legacy chat ID (optional) | - |
| `ALLOWED_USERS` | Comma-separated user IDs | Required |
| `ADMIN_USERS` | Comma-separated admin IDs | Required |
| `LOG_LEVEL` | Logging level | INFO |
| `MAX_FILE_SIZE_MB` | Max download size | 50 |
| `ENABLE_SYSTEM_MONITORING` | Enable monitoring | true |
| `ENABLE_FILE_OPERATIONS` | Enable file ops | true |
| `ENABLE_PROCESS_MANAGEMENT` | Enable process mgmt | true |

### Security Considerations

- Keep your bot token secret
- Only add trusted users to `ALLOWED_USERS`
- Limit admin access to trusted administrators
- Be cautious with `/exec` command - it runs with bot's permissions
- Use file size limits to prevent abuse
- Monitor bot logs regularly
- Consider running the bot with limited user privileges

## Logging

Logs are written to:
- **Console**: Real-time output
- **File**: `bot.log` in the bot directory

Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL

Change log level in `.env`:
```
LOG_LEVEL=DEBUG
```

## Troubleshooting

### Bot doesn't respond
1. Check if bot is running: `ps aux | grep bot.py`
2. Check logs: `tail -f bot.log`
3. Verify bot token in `.env`
4. Check internet connectivity

### "Access Denied" message
1. Get your user ID with `/start`
2. Add your user ID to `ALLOWED_USERS` in `.env`
3. Restart the bot

### Command timeout
- Increase timeout in code (default 30s)
- Check if command is hanging
- Use background execution for long-running tasks

### File download fails
- Check file size (default max 50MB)
- Verify file permissions
- Check file path

## Dependencies

- `python-telegram-bot` - Telegram Bot API wrapper
- `psutil` - System and process utilities
- `python-dotenv` - Environment variable management
- `aiofiles` - Async file operations
- `requests` - HTTP library

## Development

### Adding New Commands

1. Create command handler function:
```python
@require_auth
async def my_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hello!")
```

2. Register handler in `main()`:
```python
application.add_handler(CommandHandler("mycommand", my_command))
```

3. Add to help text in `help_command()`

### Access Control Decorators

- `@require_auth` - Requires user in ALLOWED_USERS
- `@require_admin` - Requires user in ADMIN_USERS

## Integration

### Using with Other Scripts

The bot can be used alongside the existing `telegram-notify.sh` script for notifications:

```bash
# Send notification
./telegram-notify.sh "Backup completed successfully"

# Use in scripts
echo "Task finished" | ./telegram-notify.sh
```

## License

This project is provided as-is for personal use.

## Support

For issues or questions:
1. Check logs: `tail -f bot.log`
2. Review configuration in `.env`
3. Check Telegram Bot API status
4. Verify Python dependencies are installed

## Changelog

### Version 1.0.0 (2025-12-29)
- Initial release
- Full system monitoring capabilities
- Access control system
- File operations
- Process management
- Admin commands
- Comprehensive documentation
