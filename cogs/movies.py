"""
Discord bot cog for movie rating system.
Allows users to add movies, rate them, and view tier lists.
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional, Dict, Any
import asyncio
import logging
from datetime import datetime, timedelta

# Import utility modules
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.omdb_client import search_movie
from utils.data_manager import add_movie, add_rating, get_tier_list, get_movie, get_user_rating, remove_movie, reset_tier_list, get_all_movies
from utils.embed_builder import create_movie_embed, create_tier_list_embed

logger = logging.getLogger('MovieBot.MoviesCog')


class RatingView(discord.ui.View):
    """
    Persistent view for movie rating buttons.
    Displays 10 buttons (1-10) for users to rate movies.
    """

    def __init__(self, movie_data: Dict[str, Any], guild_id: int, cog):
        # Set timeout to 24 hours
        super().__init__(timeout=86400)
        self.movie_data = movie_data
        self.guild_id = guild_id
        self.cog = cog
        self.imdb_id = movie_data.get('imdbID')

        # Create rating buttons 1-10
        for i in range(1, 11):
            button = RatingButton(rating=i, movie_data=movie_data, guild_id=guild_id)
            self.add_item(button)

    async def on_timeout(self):
        """Disable all buttons when the view times out."""
        for item in self.children:
            item.disabled = True


class RatingButton(discord.ui.Button):
    """
    Individual rating button for the RatingView.
    Handles user interactions and rating submissions.
    """

    def __init__(self, rating: int, movie_data: Dict[str, Any], guild_id: int):
        # Style buttons differently based on rating value
        if rating >= 9:
            style = discord.ButtonStyle.success  # Green for high ratings
        elif rating >= 7:
            style = discord.ButtonStyle.primary  # Blue for good ratings
        elif rating >= 5:
            style = discord.ButtonStyle.secondary  # Gray for average ratings
        else:
            style = discord.ButtonStyle.danger  # Red for low ratings

        super().__init__(
            label=str(rating),
            style=style,
            custom_id=f"rate_{movie_data.get('imdbID')}_{rating}"
        )

        self.rating = rating
        self.movie_data = movie_data
        self.guild_id = guild_id
        self.imdb_id = movie_data.get('imdbID')

    async def callback(self, interaction: discord.Interaction):
        """Handle button click - save user rating and provide feedback."""
        try:
            user_id = interaction.user.id

            # Check if user has already rated this movie
            existing_rating = await get_user_rating(self.guild_id, self.imdb_id, user_id)

            # Add or update the rating
            success = await add_rating(self.guild_id, self.imdb_id, user_id, self.rating)

            if not success:
                await interaction.response.send_message(
                    "❌ Failed to save your rating. Please try again.",
                    ephemeral=True
                )
                return

            # Prepare feedback message
            if existing_rating:
                message = f"✅ Updated your rating from **{existing_rating}** to **{self.rating}/10** for **{self.movie_data.get('Title')}**!"
            else:
                message = f"✅ You rated **{self.movie_data.get('Title')}** as **{self.rating}/10**!"

            # Send ephemeral feedback to the user
            await interaction.response.send_message(message, ephemeral=True)

            # Update the embed with new average rating
            updated_movie = await get_movie(self.guild_id, self.imdb_id)
            if updated_movie:
                # Update the movie data with new average
                self.movie_data['average_rating'] = updated_movie.get('average_rating', 0)
                self.movie_data['vote_count'] = updated_movie.get('vote_count', 0)

                # Create updated embed
                updated_embed = await create_movie_embed(self.movie_data, include_ratings=True)

                # Edit the original message with updated embed
                try:
                    await interaction.message.edit(embed=updated_embed)
                except:
                    # If editing fails, it's okay - the rating was still saved
                    pass

        except Exception as e:
            await interaction.response.send_message(
                f"❌ An error occurred: {str(e)}",
                ephemeral=True
            )


class RemoveConfirmView(discord.ui.View):
    """Confirmation view for removing a movie."""

    def __init__(self, movie_id: str, movie_title: str, guild_id: int):
        super().__init__(timeout=30)
        self.movie_id = movie_id
        self.movie_title = movie_title
        self.guild_id = guild_id

    @discord.ui.button(label="Yes, Remove", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        success = await remove_movie(self.guild_id, self.movie_id)

        if success:
            await interaction.response.edit_message(
                content=f"✅ Successfully removed **{self.movie_title}** from the rating system.",
                view=None
            )
        else:
            await interaction.response.edit_message(
                content=f"❌ Failed to remove **{self.movie_title}**. It may have already been deleted.",
                view=None
            )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Movie removal cancelled.",
            view=None
        )


class ResetConfirmView(discord.ui.View):
    """Confirmation view for resetting the tier list."""

    def __init__(self, guild_id: int, movie_count: int):
        super().__init__(timeout=30)
        self.guild_id = guild_id
        self.movie_count = movie_count

    @discord.ui.button(label="Yes, DELETE EVERYTHING", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        success, count = await reset_tier_list(self.guild_id)

        if success:
            await interaction.response.edit_message(
                content=f"✅ Successfully reset the tier list. Removed {count} movie(s) and all ratings.",
                view=None
            )
        else:
            await interaction.response.edit_message(
                content="❌ Failed to reset the tier list. Please try again.",
                view=None
            )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Tier list reset cancelled. Your data is safe!",
            view=None
        )


class MoviesCog(commands.Cog):
    """
    Cog for movie rating system functionality.
    Provides commands to add movies, rate them, and view tier lists.
    """

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        """Called when the cog is loaded."""
        print("Movies cog loaded successfully!")

    async def cog_unload(self):
        """Called when the cog is unloaded."""
        print("Movies cog unloaded.")

    @app_commands.command(name="add-movie", description="Add a movie to the rating system")
    @app_commands.describe(title="The title of the movie to add")
    async def add_movie(self, interaction: discord.Interaction, title: str):
        """
        Add a movie to the guild's rating system.
        Searches for the movie via OMDb API and creates rating buttons.
        """
        # Defer response as API call might take a moment
        await interaction.response.defer()

        try:
            logger.info(f"User {interaction.user} requested to add movie: {title}")

            # Search for the movie using OMDb API
            movie_data = await search_movie(title)

            if not movie_data:
                logger.warning(f"Movie not found: {title}")
                await interaction.followup.send(
                    f"❌ Could not find a movie with the title: **{title}**\n"
                    f"Please check the spelling and try again.",
                    ephemeral=True
                )
                return

            logger.info(f"OMDb API returned movie: {movie_data.get('Title')} ({movie_data.get('imdbID')})")
            logger.debug(f"Movie data keys from API: {list(movie_data.keys())}")

            # Check if movie already exists in the system
            guild_id = interaction.guild_id
            existing_movie = await get_movie(guild_id, movie_data.get('imdbID'))

            if existing_movie:
                logger.info(f"Movie already exists in guild {guild_id}")
                # Movie already exists - show it with current ratings
                movie_data['average_rating'] = existing_movie.get('average_rating', 0)
                movie_data['vote_count'] = existing_movie.get('vote_count', 0)

                embed = await create_movie_embed(movie_data, include_ratings=True)
                view = RatingView(movie_data, guild_id, self)

                await interaction.followup.send(
                    content="ℹ️ This movie is already in the system! You can still rate it:",
                    embed=embed,
                    view=view
                )
                return

            # Add the movie to the database
            logger.info(f"Attempting to save movie to database for guild {guild_id}")
            success = await add_movie(guild_id, movie_data)

            if not success:
                logger.error(f"Failed to save movie to database")
                await interaction.followup.send(
                    "❌ Failed to add the movie to the database. Please try again.",
                    ephemeral=True
                )
                return

            logger.info(f"Movie successfully added to database")

            # Create the embed with movie information
            embed = await create_movie_embed(movie_data, include_ratings=True)

            # Create the rating view with buttons
            view = RatingView(movie_data, guild_id, self)

            # Send the response with embed and rating buttons
            await interaction.followup.send(
                content=f"🎬 **{movie_data.get('Title')}** has been added! Rate it below:",
                embed=embed,
                view=view
            )

        except Exception as e:
            logger.error(f"Error in add_movie command: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ An error occurred while adding the movie: {str(e)}",
                ephemeral=True
            )

    @app_commands.command(name="tier-list", description="Display all movies ranked by average rating")
    async def tier_list(self, interaction: discord.Interaction):
        """
        Display all movies in the guild's system, grouped by rating tiers.
        Shows S, A, B, C, and D tiers based on average ratings.
        """
        # Defer response as fetching and processing might take a moment
        await interaction.response.defer()

        try:
            guild_id = interaction.guild_id

            # Get tier list data from database
            tier_data = await get_tier_list(guild_id)

            if not tier_data or all(not movies for movies in tier_data.values()):
                # No movies in the system
                embed = discord.Embed(
                    title="📊 Movie Tier List",
                    description="No movies have been added yet!\n\n"
                               "Use `/add-movie <title>` to add your first movie.",
                    color=discord.Color.blue(),
                    timestamp=datetime.utcnow()
                )
                embed.set_footer(text=f"Requested by {interaction.user.name}",
                               icon_url=interaction.user.avatar.url if interaction.user.avatar else None)

                await interaction.followup.send(embed=embed)
                return

            # Create tier list embed with guild name
            guild_name = interaction.guild.name if interaction.guild else "Server"
            embed = create_tier_list_embed(tier_data, guild_name)

            # Send the tier list embed
            await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(
                f"❌ An error occurred while fetching the tier list: {str(e)}",
                ephemeral=True
            )

    @app_commands.command(name="movie-info", description="View movie details without adding it to the system")
    @app_commands.describe(title="The title of the movie to look up")
    async def movie_info(self, interaction: discord.Interaction, title: str):
        """
        Display movie information without adding it to the rating system.
        Useful for previewing movies before adding them.
        """
        # Defer response as API call might take a moment
        await interaction.response.defer()

        try:
            # Search for the movie using OMDb API
            movie_data = await search_movie(title)

            if not movie_data:
                await interaction.followup.send(
                    f"❌ Could not find a movie with the title: **{title}**\n"
                    f"Please check the spelling and try again.",
                    ephemeral=True
                )
                return

            # Check if this movie is already in our system
            guild_id = interaction.guild_id
            existing_movie = await get_movie(guild_id, movie_data.get('imdbID'))

            if existing_movie:
                # Include rating data if movie exists in system
                movie_data['average_rating'] = existing_movie.get('average_rating', 0)
                movie_data['vote_count'] = existing_movie.get('vote_count', 0)

            # Create the embed with movie information
            embed = await create_movie_embed(movie_data, include_ratings=bool(existing_movie))

            # Add a note about whether the movie is in the system
            if existing_movie:
                content = f"ℹ️ **{movie_data.get('Title')}** is already in your rating system!"
            else:
                content = f"🔍 Movie information for **{movie_data.get('Title')}**\n" \
                         f"Use `/add-movie {title}` to add it to your rating system!"

            # Send the response with just the embed (no rating buttons)
            await interaction.followup.send(
                content=content,
                embed=embed
            )

        except Exception as e:
            await interaction.followup.send(
                f"❌ An error occurred while fetching movie information: {str(e)}",
                ephemeral=True
            )

    @add_movie.error
    @tier_list.error
    @movie_info.error
    async def command_error_handler(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        """
        Global error handler for all commands in this cog.
        Provides user-friendly error messages.
        """
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"⏰ This command is on cooldown. Try again in {error.retry_after:.1f} seconds.",
                ephemeral=True
            )
        elif isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
        else:
            # Log the error for debugging
            print(f"Error in {interaction.command.name}: {str(error)}")

            # Send generic error message to user
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ An unexpected error occurred. Please try again later.",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    "❌ An unexpected error occurred. Please try again later.",
                    ephemeral=True
                )

    @app_commands.command(name="remove-movie", description="Remove a movie from the rating system")
    @app_commands.describe(title="The title of the movie to remove")
    async def remove_movie_command(self, interaction: discord.Interaction, title: str):
        """
        Remove a movie from the guild's rating system.
        Searches for the movie by title and confirms before deletion.
        """
        await interaction.response.defer(ephemeral=True)

        try:
            guild_id = interaction.guild_id

            # Get all movies to search
            all_movies = await get_all_movies(guild_id)

            if not all_movies:
                await interaction.followup.send(
                    "❌ No movies in the system yet!",
                    ephemeral=True
                )
                return

            # Search for matching movies (case-insensitive)
            search_term = title.lower()
            matches = []
            for movie_id, movie_data in all_movies.items():
                movie_title = movie_data.get('Title', '').lower()
                if search_term in movie_title:
                    matches.append({
                        'id': movie_id,
                        'title': movie_data.get('Title'),
                        'year': movie_data.get('Year'),
                        'vote_count': movie_data.get('vote_count', 0)
                    })

            if not matches:
                await interaction.followup.send(
                    f"❌ No movie found matching: **{title}**",
                    ephemeral=True
                )
                return

            if len(matches) > 1:
                # Multiple matches - show list
                match_list = "\n".join([
                    f"{i+1}. **{m['title']}** ({m['year']}) - {m['vote_count']} votes"
                    for i, m in enumerate(matches[:10])
                ])
                await interaction.followup.send(
                    f"Multiple movies found matching '{title}':\n\n{match_list}\n\n"
                    f"Please be more specific with the movie title.",
                    ephemeral=True
                )
                return

            # Single match found
            movie_to_remove = matches[0]

            # Create confirmation view
            view = RemoveConfirmView(
                movie_id=movie_to_remove['id'],
                movie_title=movie_to_remove['title'],
                guild_id=guild_id
            )

            await interaction.followup.send(
                f"⚠️ Are you sure you want to remove **{movie_to_remove['title']}** ({movie_to_remove['year']})?\n"
                f"This will delete the movie and all {movie_to_remove['vote_count']} rating(s).",
                view=view,
                ephemeral=True
            )

        except Exception as e:
            logger.error(f"Error in remove_movie command: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ An error occurred: {str(e)}",
                ephemeral=True
            )

    @app_commands.command(name="reset-tier-list", description="Remove ALL movies from the rating system")
    async def reset_tier_list_command(self, interaction: discord.Interaction):
        """
        Reset the tier list by removing all movies and ratings.
        Available to all users.
        """
        await interaction.response.defer(ephemeral=True)

        try:
            guild_id = interaction.guild_id

            # Get current movie count
            all_movies = await get_all_movies(guild_id)
            movie_count = len(all_movies)

            if movie_count == 0:
                await interaction.followup.send(
                    "❌ There are no movies to remove!",
                    ephemeral=True
                )
                return

            # Create confirmation view
            view = ResetConfirmView(guild_id=guild_id, movie_count=movie_count)

            # Count total ratings
            total_ratings = sum(m.get('vote_count', 0) for m in all_movies.values())

            await interaction.followup.send(
                f"⚠️ **WARNING:** This will permanently delete:\n"
                f"- **{movie_count}** movie(s)\n"
                f"- **{total_ratings}** rating(s)\n\n"
                f"This action cannot be undone. Are you sure?",
                view=view,
                ephemeral=True
            )

        except Exception as e:
            logger.error(f"Error in reset_tier_list command: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ An error occurred: {str(e)}",
                ephemeral=True
            )


async def setup(bot: commands.Bot):
    """
    Setup function to add the cog to the bot.
    Called when the cog is loaded.
    """
    await bot.add_cog(MoviesCog(bot))