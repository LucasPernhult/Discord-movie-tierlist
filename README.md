# Movie Rating Discord Bot

A Discord bot that allows users to rate movies and maintain server-wide tier lists. Users can add movies via slash commands, and the bot fetches movie information from the OMDb API to display beautiful embeds with posters and details.

## Features

- Add movies using `/add-movie <title>` slash command
- Automatic movie data fetching from OMDb API
- Beautiful embed displays with movie posters
- Interactive rating system (1-10 stars) using buttons
- Server-wide tier list based on average ratings
- Persistent data storage using JSON
- Modern slash command interface

## Prerequisites

- Python 3.8 or higher
- Discord Bot Token
- OMDb API Key (included: `f1ed69de`)

## Setup Instructions

### Prerequisites

Before setting up the bot, ensure you have:
- Python 3.8 or higher installed
- pip (Python package manager)
- A Discord Bot Token (see instructions below)

### Step 1: Clone or Download the Project

```bash
# Clone the repository (if using git)
git clone <repository-url>
cd discord_bot

# Or simply download and extract the files
```

### Step 2: Set Up Python Environment

#### Windows Setup

1. **Check Python Installation:**
   ```cmd
   python --version
   ```
   If Python is not installed, download it from [python.org](https://www.python.org/)

2. **Create Virtual Environment:**
   ```cmd
   python -m venv venv
   ```

3. **Activate Virtual Environment:**
   ```cmd
   venv\Scripts\activate.bat
   ```

4. **Install Dependencies:**
   ```cmd
   pip install -r requirements.txt
   ```

#### Linux/Mac Setup

1. **Check Python Installation:**
   ```bash
   python3 --version
   ```
   If Python 3 is not installed:
   - **Ubuntu/Debian:** `sudo apt install python3 python3-pip python3-venv`
   - **Mac:** Install from [python.org](https://www.python.org/) or use Homebrew: `brew install python3`

2. **Create Virtual Environment:**
   ```bash
   python3 -m venv venv
   ```

3. **Activate Virtual Environment:**
   ```bash
   source venv/bin/activate
   ```

4. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Step 3: Configure Environment Variables

1. **Create the .env file:**

   **Windows:**
   ```cmd
   copy .env.example .env
   ```

   **Linux/Mac:**
   ```bash
   cp .env.example .env
   ```

2. **Edit the .env file** and add your Discord bot token:
   ```
   DISCORD_BOT_TOKEN=your_bot_token_here
   OMDB_API_KEY=f1ed69de
   ```

### Step 4: Getting a Discord Bot Token

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name
3. Go to the "Bot" section in the left sidebar
4. Click "Reset Token" and copy the token
5. **Important:** Keep this token secret! Never share it publicly
6. Paste the token in your `.env` file

### Step 5: Inviting the Bot to Your Server

1. In the Discord Developer Portal, go to your application
2. Navigate to "OAuth2" → "URL Generator"
3. Select the following scopes:
   - `bot`
   - `applications.commands`
4. Select the following bot permissions:
   - Send Messages
   - Embed Links
   - Attach Files
   - Read Message History
   - Use Slash Commands
   - Add Reactions
   - Manage Messages (for cleaning up interactions)
5. Copy the generated URL and open it in your browser
6. Select your server and authorize the bot

## Running the Bot

### Windows

#### Basic Run:
```cmd
:: Activate virtual environment
venv\Scripts\activate.bat

:: Run the bot
python bot.py
```

#### Run with Auto-Restart (PowerShell):
```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run with auto-restart
while ($true) {
    python bot.py
    Write-Host "Bot stopped. Restarting in 5 seconds..."
    Start-Sleep -Seconds 5
}
```

#### Run with Auto-Restart (Command Prompt):
```cmd
@echo off
:start
call venv\Scripts\activate.bat
python bot.py
echo Bot stopped. Restarting in 5 seconds...
timeout /t 5
goto start
```

### Linux/Mac

#### Basic Run:
```bash
# Activate virtual environment
source venv/bin/activate

# Run the bot
python3 bot.py
```

#### Run with Auto-Restart:
```bash
# Activate virtual environment
source venv/bin/activate

# Run with auto-restart
while true; do
    python3 bot.py
    echo "Bot stopped. Restarting in 5 seconds..."
    sleep 5
done
```

### Running Without Virtual Environment

If you prefer not to use a virtual environment (not recommended):

**Windows:**
```cmd
pip install -r requirements.txt
python bot.py
```

**Linux/Mac:**
```bash
pip3 install -r requirements.txt
python3 bot.py
```

## Quick Start Guide

### For Windows Users:

1. **First Time Setup:**
   ```cmd
   :: Create virtual environment
   python -m venv venv

   :: Activate it
   venv\Scripts\activate.bat

   :: Install dependencies
   pip install -r requirements.txt

   :: Create .env file
   copy .env.example .env

   :: Edit .env file and add your token
   notepad .env
   ```

2. **Every Time You Run:**
   ```cmd
   venv\Scripts\activate.bat
   python bot.py
   ```

### For Linux/Mac Users:

1. **First Time Setup:**
   ```bash
   # Create virtual environment
   python3 -m venv venv

   # Activate it
   source venv/bin/activate

   # Install dependencies
   pip install -r requirements.txt

   # Create .env file
   cp .env.example .env

   # Edit .env file and add your token
   nano .env  # or use your preferred editor
   ```

2. **Every Time You Run:**
   ```bash
   source venv/bin/activate
   python3 bot.py
   ```

## Project Structure

```
discord_bot/
├── bot.py              # Main bot file
├── .env                # Environment variables (create from .env.example)
├── .env.example        # Environment template
├── requirements.txt    # Python dependencies
├── README.md          # This file
├── bot.log           # Bot logs (created automatically)
├── cogs/             # Command modules
│   └── (command files will go here)
├── utils/            # Helper functions
│   └── (utility files will go here)
└── data/             # Data storage
    └── movies.json   # Movie database (created automatically)
```

## Usage

Once the bot is running and added to your server:

1. Use `/add-movie <movie_title>` to add a movie
2. The bot will fetch movie data and display it in an embed
3. Click the rating buttons (1-10) to rate the movie
4. View the tier list with `/tierlist` (coming soon)
5. Search for movies with `/search <query>` (coming soon)

## Development

### Adding New Commands

To add new commands, create a new cog file in the `cogs/` folder. The bot will automatically load all Python files in that directory.

Example cog structure:
```python
from discord.ext import commands
from discord import app_commands

class MyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="mycommand")
    async def my_command(self, interaction: discord.Interaction):
        await interaction.response.send_message("Hello!")

async def setup(bot):
    await bot.add_cog(MyCog(bot))
```

### Data Storage

The bot uses JSON for data persistence. The `movies.json` file in the `data/` folder stores all movie ratings and information. This file is created automatically when the first movie is added.

## Troubleshooting

### Python is not installed or not in PATH
**Windows:**
- Download Python from [python.org](https://www.python.org/)
- During installation, check "Add Python to PATH"
- Restart your command prompt after installation

**Linux/Mac:**
- Install Python 3 using your package manager
- Ubuntu/Debian: `sudo apt install python3 python3-pip`
- Mac: Use Homebrew `brew install python3` or download from [python.org](https://www.python.org/)

### Virtual environment not found
- Make sure you're in the correct directory (discord_bot)
- Create the virtual environment: `python -m venv venv` (Windows) or `python3 -m venv venv` (Linux/Mac)
- If you see "venv is not a module", install it: `apt install python3-venv` (Ubuntu/Debian)

### Bot is not responding to commands
- Ensure the bot has the necessary permissions in your server
- Check that slash commands are synced (happens automatically on startup)
- Wait a few minutes for Discord to register new slash commands
- Check `bot.log` for error messages
- Verify the bot is online in your Discord server member list

### "DISCORD_BOT_TOKEN not found" error
- Make sure you created the `.env` file (not `.env.example`)
- Verify the token is correctly pasted in the `.env` file
- Ensure there are no extra spaces or quotes around the token
- Check that the .env file is in the same directory as bot.py

### Failed to install dependencies
- Ensure your virtual environment is activated
- Update pip: `pip install --upgrade pip`
- If specific packages fail, try installing them individually
- On Windows, you might need Visual C++ Build Tools for some packages

### OMDb API not working
- Check that the API key in `.env` is correct
- Verify you have internet connection
- The free API has a limit of 1,000 requests per day

### Permission errors on Linux/Mac
- Make scripts executable: `chmod +x run.sh setup.sh` (no longer needed with manual commands)
- Use `sudo` for system-wide package installations (not recommended)
- Always prefer virtual environments to avoid permission issues

## Support

For issues or questions:
1. Check the `bot.log` file for detailed error messages
2. Ensure all dependencies are installed correctly
3. Verify your Discord bot token is valid
4. Check that the bot has proper permissions in your server

## License

This project is provided as-is for educational and personal use.

## Acknowledgments

- Built with [discord.py](https://github.com/Rapptz/discord.py)
- Movie data from [OMDb API](http://www.omdbapi.com/)
```