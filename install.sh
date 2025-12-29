#!/bin/bash

# Installation script for Private Telegram Bot

set -e

echo "🤖 Installing Private Telegram Bot..."

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit .env file and add your:"
    echo "   - TELEGRAM_BOT_TOKEN"
    echo "   - ALLOWED_USERS (your Telegram user ID)"
    echo "   - ADMIN_USERS (your Telegram user ID)"
    echo ""
    echo "To get your user ID, run the bot first and use /start command"
else
    echo "✅ .env file already exists"
fi

# Make bot executable
chmod +x bot.py

echo ""
echo "✅ Installation complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your bot token and settings"
echo "2. Run: source venv/bin/activate"
echo "3. Run: ./bot.py"
echo ""
