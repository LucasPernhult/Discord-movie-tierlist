"""
Example Cog Template
This file demonstrates the structure for creating command cogs.
Replace this with your actual movie commands implementation.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging

logger = logging.getLogger('MovieBot.ExampleCog')


class ExampleCog(commands.Cog):
    """Example cog with basic command structure."""

    def __init__(self, bot):
        """Initialize the cog."""
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        """Event triggered when the cog is ready."""
        logger.info(f"{self.__class__.__name__} is ready!")

    @app_commands.command(name="ping", description="Check the bot's latency")
    async def ping(self, interaction: discord.Interaction):
        """
        Simple ping command to check bot responsiveness.

        Args:
            interaction: Discord interaction object
        """
        latency = round(self.bot.latency * 1000)
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Latency: {latency}ms",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="help", description="Get help with bot commands")
    async def help_command(self, interaction: discord.Interaction):
        """
        Display help information about bot commands.

        Args:
            interaction: Discord interaction object
        """
        embed = discord.Embed(
            title="🎬 Movie Rating Bot Help",
            description="Here are the available commands:",
            color=discord.Color.blue()
        )

        # Add fields for each command category
        embed.add_field(
            name="🎥 Movie Commands",
            value=(
                "`/add-movie <title>` - Add a movie to rate\n"
                "`/search <query>` - Search for movies\n"
                "`/movie-info <title>` - Get movie information"
            ),
            inline=False
        )

        embed.add_field(
            name="⭐ Rating Commands",
            value=(
                "`/rate` - Rate a movie (interactive)\n"
                "`/my-ratings` - View your ratings\n"
                "`/tierlist` - View the server tier list"
            ),
            inline=False
        )

        embed.add_field(
            name="⚙️ Utility Commands",
            value=(
                "`/ping` - Check bot latency\n"
                "`/help` - Show this help message\n"
                "`/about` - About the bot"
            ),
            inline=False
        )

        embed.set_footer(text="Use /help <command> for detailed command info")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="about", description="Information about the bot")
    async def about(self, interaction: discord.Interaction):
        """
        Display information about the bot.

        Args:
            interaction: Discord interaction object
        """
        embed = discord.Embed(
            title="🎬 Movie Rating Bot",
            description=(
                "A Discord bot for rating movies and creating tier lists!\n\n"
                "**Features:**\n"
                "• Add movies from OMDb database\n"
                "• Rate movies 1-10 with interactive buttons\n"
                "• View server-wide tier lists\n"
                "• Beautiful embed displays with posters\n"
                "• Persistent data storage"
            ),
            color=discord.Color.purple()
        )

        embed.add_field(
            name="Statistics",
            value=(
                f"Servers: {len(self.bot.guilds)}\n"
                f"Users: {len(self.bot.users)}\n"
                f"Latency: {round(self.bot.latency * 1000)}ms"
            ),
            inline=True
        )

        embed.add_field(
            name="Resources",
            value=(
                "[Invite Bot](https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_ID&permissions=274878220352&scope=bot%20applications.commands)\n"
                "[Support Server](https://discord.gg/your-server)\n"
                "[GitHub](https://github.com/your-repo)"
            ),
            inline=True
        )

        embed.set_footer(text="Made with discord.py | Data from OMDb API")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # Error handler for this cog
    async def cog_app_command_error(self, interaction: discord.Interaction,
                                   error: app_commands.AppCommandError):
        """
        Handle errors for commands in this cog.

        Args:
            interaction: Discord interaction object
            error: The error that occurred
        """
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"Command on cooldown! Try again in {error.retry_after:.2f} seconds.",
                ephemeral=True
            )
        else:
            logger.error(f"Error in {interaction.command.name}: {error}")
            await interaction.response.send_message(
                "An error occurred while processing your command.",
                ephemeral=True
            )


async def setup(bot):
    """Setup function to add the cog to the bot."""
    await bot.add_cog(ExampleCog(bot))