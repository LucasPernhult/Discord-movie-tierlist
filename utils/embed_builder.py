"""
Embed Builder for creating beautiful Discord embeds.
Handles the creation of consistent, visually appealing message embeds.
"""

import discord
from typing import Optional, Dict, Any, List
from datetime import datetime


class EmbedBuilder:
    """Builder class for creating Discord embeds with consistent styling."""

    # Color scheme for different embed types
    COLORS = {
        'success': 0x00ff00,  # Green
        'error': 0xff0000,    # Red
        'warning': 0xffaa00,  # Orange
        'info': 0x0099ff,     # Blue
        'movie': 0x6b46c1,    # Purple
        'rating': 0xffd700,   # Gold
        'tier_s': 0xff0000,   # Red for S-tier
        'tier_a': 0xff7f00,   # Orange for A-tier
        'tier_b': 0xffff00,   # Yellow for B-tier
        'tier_c': 0x00ff00,   # Green for C-tier
        'tier_d': 0x0000ff,   # Blue for D-tier
        'tier_f': 0x800080,   # Purple for F-tier
    }

    @classmethod
    def create_movie_embed(cls, movie_data: Dict[str, Any],
                          include_ratings: bool = False) -> discord.Embed:
        """
        Create a rich embed for displaying movie information.
        Uses OMDb API field names (Title, Year, Poster, etc.)

        Args:
            movie_data: Dictionary containing movie information from OMDb API
            include_ratings: Whether to include server ratings (requires average_rating and vote_count)

        Returns:
            Discord embed object
        """
        # Create the base embed using OMDb API field names
        embed = discord.Embed(
            title=f"{movie_data.get('Title', 'Unknown')} ({movie_data.get('Year', 'N/A')})",
            description=movie_data.get('Plot', 'No plot available'),
            color=cls.COLORS['movie'],
            timestamp=datetime.utcnow()
        )

        # Add poster as thumbnail if available
        poster = movie_data.get('Poster')
        if poster and poster != '' and poster != 'N/A':
            embed.set_thumbnail(url=poster)

        # Basic movie information
        embed.add_field(
            name="📊 Basic Info",
            value=(
                f"**Director:** {movie_data.get('Director', 'N/A')}\n"
                f"**Genre:** {movie_data.get('Genre', 'N/A')}\n"
                f"**Runtime:** {movie_data.get('Runtime', 'N/A')}\n"
                f"**Rated:** {movie_data.get('Rated', 'N/A')}"
            ),
            inline=True
        )

        # Cast information
        actors = movie_data.get('Actors', 'N/A')
        if len(actors) > 100:
            actors = actors[:97] + "..."
        embed.add_field(
            name="🎭 Cast",
            value=actors,
            inline=True
        )

        # Ratings from external sources (OMDb API format)
        ratings = movie_data.get('Ratings', [])
        if ratings and isinstance(ratings, list):
            ratings_text = []
            for rating in ratings:
                source = rating.get('Source', '')
                value = rating.get('Value', '')
                if 'Internet Movie Database' in source:
                    ratings_text.append(f"⭐ IMDb: {value}")
                elif 'Rotten Tomatoes' in source:
                    ratings_text.append(f"🍅 Rotten Tomatoes: {value}")
                elif 'Metacritic' in source:
                    ratings_text.append(f"🎮 Metacritic: {value}")
                elif source and value:
                    ratings_text.append(f"📊 {source}: {value}")

            if ratings_text:
                embed.add_field(
                    name="🏆 Critics Ratings",
                    value="\n".join(ratings_text[:3]),  # Limit to 3 ratings
                    inline=False
                )

        # Server rating if available
        if include_ratings:
            avg_rating = movie_data.get('average_rating', 0)
            vote_count = movie_data.get('vote_count', 0)
            if avg_rating > 0:
                stars = cls._get_star_rating(avg_rating)
                embed.add_field(
                    name="🌟 Server Rating",
                    value=f"{stars}\n{avg_rating:.1f}/10 ({vote_count} vote{'s' if vote_count != 1 else ''})",
                    inline=False
                )

        # Additional information
        awards = movie_data.get('Awards')
        if awards and awards != 'N/A':
            embed.add_field(
                name="🏅 Awards",
                value=awards[:100],  # Limit length
                inline=False
            )

        # Footer
        embed.set_footer(text="Data from OMDb API | Rate with buttons below")

        return embed

    @classmethod
    def create_tier_list_embed(cls, tier_list: List[Dict[str, Any]],
                              guild_name: str) -> discord.Embed:
        """
        Create an embed displaying the movie tier list.

        Args:
            tier_list: List of movies sorted by rating
            guild_name: Name of the Discord guild

        Returns:
            Discord embed object
        """
        embed = discord.Embed(
            title=f"🎬 {guild_name} Movie Tier List",
            description="Top rated movies in this server",
            color=cls.COLORS['rating'],
            timestamp=datetime.utcnow()
        )

        if not tier_list:
            embed.description = "No movies have been rated yet! Use `/add-movie` to get started."
            return embed

        # Group movies by tier
        tiers = cls._group_by_tier(tier_list)

        for tier_name, tier_movies in tiers.items():
            if not tier_movies:
                continue

            # Create field for each tier
            tier_text = []
            for i, movie in enumerate(tier_movies[:5], 1):  # Limit to 5 per tier
                rating = movie['average_rating']
                votes = movie['total_ratings']
                title = movie['title'][:30]  # Truncate long titles

                tier_text.append(
                    f"{i}. **{title}** - {rating:.1f}/10 ({votes} votes)"
                )

            embed.add_field(
                name=f"{cls._get_tier_emoji(tier_name)} {tier_name}-Tier",
                value="\n".join(tier_text),
                inline=False
            )

        # Statistics footer
        total_movies = len(tier_list)
        total_votes = sum(m['total_ratings'] for m in tier_list)
        embed.set_footer(text=f"Total: {total_movies} movies | {total_votes} ratings")

        return embed

    @classmethod
    def create_error_embed(cls, title: str, description: str) -> discord.Embed:
        """
        Create an error embed.

        Args:
            title: Error title
            description: Error description

        Returns:
            Discord embed object
        """
        return discord.Embed(
            title=f"❌ {title}",
            description=description,
            color=cls.COLORS['error'],
            timestamp=datetime.utcnow()
        )

    @classmethod
    def create_success_embed(cls, title: str, description: str) -> discord.Embed:
        """
        Create a success embed.

        Args:
            title: Success title
            description: Success description

        Returns:
            Discord embed object
        """
        return discord.Embed(
            title=f"✅ {title}",
            description=description,
            color=cls.COLORS['success'],
            timestamp=datetime.utcnow()
        )

    @classmethod
    def create_info_embed(cls, title: str, description: str) -> discord.Embed:
        """
        Create an informational embed.

        Args:
            title: Info title
            description: Info description

        Returns:
            Discord embed object
        """
        return discord.Embed(
            title=f"ℹ️ {title}",
            description=description,
            color=cls.COLORS['info'],
            timestamp=datetime.utcnow()
        )

    @classmethod
    def create_search_results_embed(cls, results: List[Dict[str, Any]],
                                   query: str) -> discord.Embed:
        """
        Create an embed for search results.

        Args:
            results: List of search results
            query: Original search query

        Returns:
            Discord embed object
        """
        embed = discord.Embed(
            title=f"🔍 Search Results for: {query}",
            color=cls.COLORS['info'],
            timestamp=datetime.utcnow()
        )

        if not results:
            embed.description = "No movies found matching your search."
            return embed

        # Add each result as a field (limit to 10)
        for i, movie in enumerate(results[:10], 1):
            embed.add_field(
                name=f"{i}. {movie.get('Title', 'Unknown')} ({movie.get('Year', 'N/A')})",
                value=f"IMDb ID: `{movie.get('imdbID', 'N/A')}`",
                inline=False
            )

        if len(results) > 10:
            embed.set_footer(text=f"Showing 10 of {len(results)} results")
        else:
            embed.set_footer(text=f"Found {len(results)} result(s)")

        return embed

    @staticmethod
    def _get_star_rating(rating: float) -> str:
        """Convert numeric rating to star representation."""
        full_stars = int(rating)
        half_star = 1 if rating - full_stars >= 0.5 else 0
        empty_stars = 10 - full_stars - half_star

        return "⭐" * full_stars + "✨" * half_star + "☆" * empty_stars

    @staticmethod
    def _get_tier_emoji(tier: str) -> str:
        """Get emoji for tier."""
        tier_emojis = {
            'S': '🔴',
            'A': '🟠',
            'B': '🟡',
            'C': '🟢',
            'D': '🔵',
            'F': '🟣'
        }
        return tier_emojis.get(tier, '⚪')

    @staticmethod
    def _group_by_tier(tier_list: List[Dict[str, Any]]) -> Dict[str, List]:
        """Group movies into tiers based on rating."""
        tiers = {
            'S': [],  # 9.0-10.0
            'A': [],  # 8.0-8.9
            'B': [],  # 7.0-7.9
            'C': [],  # 6.0-6.9
            'D': [],  # 5.0-5.9
            'F': []   # Below 5.0
        }

        for movie in tier_list:
            rating = movie['average_rating']
            if rating >= 9.0:
                tiers['S'].append(movie)
            elif rating >= 8.0:
                tiers['A'].append(movie)
            elif rating >= 7.0:
                tiers['B'].append(movie)
            elif rating >= 6.0:
                tiers['C'].append(movie)
            elif rating >= 5.0:
                tiers['D'].append(movie)
            else:
                tiers['F'].append(movie)

        return tiers

# Convenience functions for easy importing
_global_builder = None


def get_builder():
    """Get or create the global EmbedBuilder instance."""
    global _global_builder
    if _global_builder is None:
        _global_builder = EmbedBuilder()
    return _global_builder


async def create_movie_embed(movie_data: dict, include_ratings: bool = False) -> discord.Embed:
    """Create an embed for movie information."""
    builder = get_builder()
    return builder.create_movie_embed(movie_data, include_ratings)


def create_tier_list_embed(tier_data: Dict[str, List[Dict[str, Any]]], guild_name: str = "Server") -> discord.Embed:
    """Create embeds for tier list display.

    Args:
        tier_data: Dictionary with tier keys (S, A, B, C, D) and movie lists
        guild_name: Name of the guild for the embed title

    Returns:
        Discord embed object
    """
    builder = get_builder()

    # Convert tier dictionary to flat list of movies
    # The class method expects a list, so we flatten the tier_data
    flat_movie_list = []
    for tier_movies in tier_data.values():
        flat_movie_list.extend(tier_movies)

    return builder.create_tier_list_embed(flat_movie_list, guild_name)


def create_error_embed(title: str, description: str) -> discord.Embed:
    """Create an error embed."""
    builder = get_builder()
    return builder.create_error_embed(title, description)


def create_success_embed(title: str, description: str) -> discord.Embed:
    """Create a success embed."""
    builder = get_builder()
    return builder.create_success_embed(title, description)
