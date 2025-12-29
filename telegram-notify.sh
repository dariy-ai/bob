#!/bin/bash

# Telegram Notification Script
# Usage:
#   ./telegram-notify.sh here is the message!
#   echo "message" | ./telegram-notify.sh
#   command | ./telegram-notify.sh "Prefix:"
#
# Required environment variables:
#   TELEGRAM_BOT_TOKEN - Your Telegram bot token
#   TELEGRAM_CHAT_ID   - The chat ID to send messages to
[ -f "/home/.telegram_env" ] && source "$HOME/.telegram_env"

# Check if input is coming from stdin (pipe)
if [ -p /dev/stdin ]; then
    # Read from stdin
    STDIN_INPUT=$(cat)
    # If arguments provided, use them as prefix
    if [ -n "$1" ]; then
        MESSAGE="$* $STDIN_INPUT"
    else
        MESSAGE="$STDIN_INPUT"
    fi
else
    # Check if message is provided as argument
    if [ -z "$1" ]; then
        echo "Error: No message provided"
        echo "Usage: $0 here is the message!"
        echo "   or: echo 'message' | $0"
        exit 1
    fi
    MESSAGE="$*"
fi

# Check if required environment variables are set
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "Error: TELEGRAM_BOT_TOKEN environment variable is not set"
    exit 1
fi

if [ -z "$TELEGRAM_CHAT_ID" ]; then
    echo "Error: TELEGRAM_CHAT_ID environment variable is not set"
    exit 1
fi

# Escape special characters for MarkdownV2
# Characters that need escaping: _ * [ ] ( ) ~ ` > # + - = | { } . !
# However, we want to preserve intentional markdown formatting (* for bold, etc.)
# So we only escape characters that aren't already part of markdown syntax
escape_markdownv2() {
    local text="$1"
    # Escape all special MarkdownV2 characters
    # Must escape: _ * [ ] ( ) ~ ` > # + - = | { } . !
    # Do this character by character to avoid sed regex issues
    text="${text//\\/\\\\}"  # Backslash first
    # text="${text//_/\\_}"    # Underscore
    # text="${text//\*/\\*}"   # Asterisk
    text="${text//\[/\\[}"   # Left bracket
    text="${text//\]/\\]}"   # Right bracket
    text="${text//\(/\\(}"   # Left paren
    text="${text//\)/\\)}"   # Right paren
    # text="${text//\~/\\~}"   # Tilde
    # text="${text//\`/\\\`}"  # Backtick
    text="${text//>/\\>}"    # Greater than
    # text="${text//#/\\#}"    # Hash
    text="${text//+/\\+}"    # Plus
    text="${text//-/\\-}"    # Hyphen
    text="${text//=/\\=}"    # Equals
    text="${text//|/\\|}"    # Pipe
    text="${text//\{/\\\{}"  # Left brace
    text="${text//\}/\\\}}"  # Right brace
    text="${text//./\\.}"    # Period
    text="${text//!/\\!}"    # Exclamation
    echo "$text"
}

# Check if message already contains escaped characters (for manual formatting)
# If the message contains backslash escapes, assume it's already formatted
if echo "$MESSAGE" | grep -q '\\'; then
    # Message is already escaped, use as-is
    ESCAPED_MESSAGE="$MESSAGE"
else
    # Auto-escape the message
    ESCAPED_MESSAGE=$(escape_markdownv2 "$MESSAGE")
fi

# Telegram API endpoint
API_URL="https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage"

# Properly escape the message for JSON using jq
# Enable MarkdownV2 parse mode for formatting support
JSON_PAYLOAD=$(jq -n \
    --arg chat_id "$TELEGRAM_CHAT_ID" \
    --arg text "$ESCAPED_MESSAGE" \
    '{chat_id: $chat_id, text: $text, parse_mode: "MarkdownV2"}')

# Send the message using curl
RESPONSE=$(curl -s -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    -d "$JSON_PAYLOAD")

# Check if the request was successful
if echo "$RESPONSE" | grep -q '"ok":true'; then
    echo "Message sent successfully!"
    exit 0
else
    echo "Failed to send message"
    echo "Response: $RESPONSE"
    exit 1
fi
