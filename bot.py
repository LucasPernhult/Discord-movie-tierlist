"""
Movie Rating Bot - Main Bot File
A Discord bot for rating movies and maintaining tier lists.
"""

import os
import sys
import logging
import asyncio
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('MovieBot')


class MovieBot(commands.Bot):
    """Custom bot class for the Movie Rating Bot."""

    def __init__(self):
        # Set up intents - using only non-privileged intents for slash commands
        intents = discord.Intents.default()
        intents.guilds = True          # Required for guild events

        # NOTE: message_content and members are PRIVILEGED intents
        # They must be enabled in Discord Developer Portal if needed
        # For this bot, slash commands work fine without them!

        # Initialize bot with command prefix (even though we'll use slash commands)
        super().__init__(
            command_prefix='!',  # Fallback prefix, we'll primarily use slash commands
            intents=intents,
            help_command=None  # Disable default help command
        )

        # Store the bot's startup time
        self.start_time = None

    async def setup_hook(self):
        """Initialize the bot, load cogs, and sync commands."""
        logger.info("Starting bot setup...")

        # Load all cogs from the cogs folder
        await self.load_cogs()

        # Sync slash commands with Discord
        logger.info("Syncing slash commands...")
        try:
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} slash commands")
        except Exception as e:
            logger.error(f"Failed to sync slash commands: {e}")

    async def load_cogs(self):
        """Load all cog extensions from the cogs folder."""
        cogs_dir = Path(__file__).parent / 'cogs'

        # Ensure cogs directory exists
        if not cogs_dir.exists():
            logger.warning("Cogs directory not found, creating it...")
            cogs_dir.mkdir(exist_ok=True)
            return

        # Load each Python file in the cogs directory
        for cog_file in cogs_dir.glob('*.py'):
            if cog_file.name.startswith('_'):
                continue  # Skip files starting with underscore

            cog_name = f'cogs.{cog_file.stem}'
            try:
                await self.load_extension(cog_name)
                logger.info(f"Loaded cog: {cog_name}")
            except Exception as e:
                logger.error(f"Failed to load cog {cog_name}: {e}")

    async def on_ready(self):
        """Event triggered when the bot is ready and connected."""
        self.start_time = discord.utils.utcnow()
        logger.info(f"Bot is ready! Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guilds")

        # Set bot activity
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="movies | /add-movie"
        )
        await self.change_presence(activity=activity)

    async def on_guild_join(self, guild):
        """Event triggered when the bot joins a new guild."""
        logger.info(f"Joined new guild: {guild.name} (ID: {guild.id})")

    async def on_guild_remove(self, guild):
        """Event triggered when the bot is removed from a guild."""
        logger.info(f"Removed from guild: {guild.name} (ID: {guild.id})")

    async def on_app_command_error(self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
        """Global error handler for slash commands."""
        # Check if we've already responded to the interaction
        if interaction.response.is_done():
            send_method = interaction.followup.send
        else:
            send_method = interaction.response.send_message

        if isinstance(error, discord.app_commands.CommandOnCooldown):
            await send_method(
                f"Command is on cooldown. Try again in {error.retry_after:.2f} seconds.",
                ephemeral=True
            )
        elif isinstance(error, discord.app_commands.MissingPermissions):
            await send_method(
                "You don't have permission to use this command.",
                ephemeral=True
            )
        elif isinstance(error, discord.app_commands.BotMissingPermissions):
            await send_method(
                "I don't have the necessary permissions to execute this command.",
                ephemeral=True
            )
        else:
            logger.error(f"Unhandled app command error: {error}")
            await send_method(
                "An error occurred while processing your command. Please try again later.",
                ephemeral=True
            )


async def main():
    """Main function to run the bot."""
    # Get bot token from environment variable
    token = os.getenv('DISCORD_BOT_TOKEN')

    if not token:
        logger.error("DISCORD_BOT_TOKEN not found in environment variables!")
        logger.error("Please create a .env file with your bot token.")
        return

    # Create bot instance
    bot = MovieBot()

    try:
        # Start the bot
        await bot.start(token)
    except discord.LoginFailure:
        logger.error("Invalid bot token! Please check your DISCORD_BOT_TOKEN.")
    except Exception as e:
        logger.error(f"An error occurred while running the bot: {e}")
    finally:
        # Ensure proper cleanup
        await bot.close()


if __name__ == "__main__":
    # Run the bot
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot shutdown requested by user.")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
