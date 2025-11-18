"""
Data Manager for handling JSON file operations.
Manages movie data persistence using JSON storage.
"""

import json
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger('MovieBot.DataManager')


class DataManager:
    """Manages movie data storage and retrieval using JSON."""

    def __init__(self, data_file: str = 'data/movies.json'):
        """
        Initialize the DataManager.

        Args:
            data_file: Path to the JSON file for data storage
        """
        self.data_file = Path(data_file)
        self.data: Dict[str, Any] = {}
        self._lock = asyncio.Lock()

        # Ensure data directory exists
        self.data_file.parent.mkdir(parents=True, exist_ok=True)

        # Load existing data
        self._load_data()

    def _load_data(self):
        """Load data from the JSON file."""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
                logger.info(f"Loaded data from {self.data_file}")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to load JSON data: {e}")
                self.data = self._get_default_data()
                self._save_data()
            except Exception as e:
                logger.error(f"Error loading data file: {e}")
                self.data = self._get_default_data()
        else:
            logger.info("No existing data file found, creating new one")
            self.data = self._get_default_data()
            self._save_data()

    def _get_default_data(self) -> Dict[str, Any]:
        """Get the default data structure."""
        return {
            'guilds': {},  # Each guild will have its own movies and ratings
            'metadata': {
                'created_at': datetime.utcnow().isoformat(),
                'version': '2.0.0'
            }
        }

    def _ensure_guild_structure(self, guild_id: str) -> None:
        """Ensure a guild has the proper data structure."""
        if 'guilds' not in self.data:
            self.data['guilds'] = {}
        if guild_id not in self.data['guilds']:
            self.data['guilds'][guild_id] = {
                'movies': {},
                'ratings': {},
                'settings': {},
                'joined_at': datetime.utcnow().isoformat()
            }

    def _save_data(self):
        """Save data to the JSON file."""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            logger.debug("Data saved successfully")
        except Exception as e:
            logger.error(f"Failed to save data: {e}")

    async def save_data_async(self):
        """Asynchronously save data to the JSON file."""
        async with self._lock:
            await asyncio.to_thread(self._save_data)

    async def add_movie(self, guild_id: int, movie_data: Dict[str, Any]) -> bool:
        """
        Add a movie to a guild's collection.

        Args:
            guild_id: Discord guild ID
            movie_data: Dictionary containing movie information (must include imdbID)

        Returns:
            True if successful, False otherwise
        """
        async with self._lock:
            try:
                guild_str = str(guild_id)
                logger.info(f"Adding movie for guild {guild_str}")

                self._ensure_guild_structure(guild_str)

                # Extract IMDb ID from movie data
                movie_id = movie_data.get('imdbID')
                if not movie_id:
                    logger.error(f"Movie data missing imdbID. Data keys: {list(movie_data.keys())}")
                    logger.error(f"Full movie data: {movie_data}")
                    return False

                logger.info(f"Adding movie with imdbID: {movie_id}, Title: {movie_data.get('Title', 'Unknown')}")

                # Store the movie in the guild's collection
                self.data['guilds'][guild_str]['movies'][movie_id] = {
                    **movie_data,
                    'added_at': datetime.utcnow().isoformat()
                }

                logger.info(f"Movie data stored in memory, now saving to disk...")
                await asyncio.to_thread(self._save_data)
                logger.info(f"Movie successfully saved to {self.data_file}")
                return True
            except Exception as e:
                logger.error(f"Failed to add movie: {e}", exc_info=True)
                return False

    async def get_movie(self, guild_id: int, movie_id: str) -> Optional[Dict[str, Any]]:
        """
        Get movie data by ID from a guild's collection.

        Args:
            guild_id: Discord guild ID
            movie_id: The movie's IMDb ID

        Returns:
            Movie data dictionary or None if not found
        """
        async with self._lock:
            guild_str = str(guild_id)
            if guild_str not in self.data.get('guilds', {}):
                return None

            movie = self.data['guilds'][guild_str].get('movies', {}).get(movie_id)
            if movie:
                # Make a copy to avoid modifying stored data
                movie = dict(movie)
                # Calculate average rating and vote count
                ratings = self.data['guilds'][guild_str].get('ratings', {}).get(movie_id, {})
                if ratings:
                    rating_values = [r['rating'] for r in ratings.values()]
                    movie['average_rating'] = sum(rating_values) / len(rating_values)
                    movie['vote_count'] = len(rating_values)
                else:
                    movie['average_rating'] = 0
                    movie['vote_count'] = 0

            return movie

    async def add_rating(self, guild_id: int, movie_id: str, user_id: int, rating: int) -> bool:
        """
        Add or update a user's rating for a movie.

        Args:
            guild_id: Discord guild ID
            movie_id: Movie unique identifier
            user_id: Discord user ID
            rating: Rating value (1-10)

        Returns:
            True if successful, False otherwise
        """
        async with self._lock:
            try:
                guild_str = str(guild_id)
                self._ensure_guild_structure(guild_str)

                # Initialize ratings for this movie if needed
                if movie_id not in self.data['guilds'][guild_str]['ratings']:
                    self.data['guilds'][guild_str]['ratings'][movie_id] = {}

                # Store the rating
                self.data['guilds'][guild_str]['ratings'][movie_id][str(user_id)] = {
                    'rating': rating,
                    'timestamp': datetime.utcnow().isoformat()
                }

                await asyncio.to_thread(self._save_data)
                return True
            except Exception as e:
                logger.error(f"Failed to add rating: {e}")
                return False

    async def get_movie_ratings(self, guild_id: int, movie_id: str) -> Dict[str, Any]:
        """
        Get all ratings for a movie in a specific guild.

        Args:
            guild_id: Discord guild ID
            movie_id: Movie unique identifier

        Returns:
            Dictionary of user ratings
        """
        async with self._lock:
            guild_str = str(guild_id)
            if guild_str not in self.data.get('guilds', {}):
                return {}
            return self.data['guilds'][guild_str].get('ratings', {}).get(movie_id, {})

    async def get_average_rating(self, guild_id: int, movie_id: str) -> Optional[float]:
        """
        Calculate the average rating for a movie in a guild.

        Args:
            guild_id: Discord guild ID
            movie_id: Movie unique identifier

        Returns:
            Average rating or None if no ratings exist
        """
        ratings = await self.get_movie_ratings(guild_id, movie_id)
        if not ratings:
            return None

        rating_values = [r['rating'] for r in ratings.values()]
        return sum(rating_values) / len(rating_values) if rating_values else None

    async def get_tier_list(self, guild_id: int) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get movies grouped by rating tiers for a guild.

        Args:
            guild_id: Discord guild ID

        Returns:
            Dictionary with tier keys (S, A, B, C, D) and movie lists
        """
        async with self._lock:
            guild_str = str(guild_id)
            if guild_str not in self.data.get('guilds', {}):
                return {'S': [], 'A': [], 'B': [], 'C': [], 'D': []}

            guild_data = self.data['guilds'][guild_str]
            movies_with_ratings = []

            # Calculate average ratings for all movies with ratings
            for movie_id, movie_data in guild_data.get('movies', {}).items():
                ratings = guild_data.get('ratings', {}).get(movie_id, {})

                if ratings:
                    rating_values = [r['rating'] for r in ratings.values()]
                    avg_rating = sum(rating_values) / len(rating_values)

                    movies_with_ratings.append({
                        'movie_id': movie_id,
                        'title': movie_data.get('Title', 'Unknown'),
                        'year': movie_data.get('Year', 'N/A'),
                        'average_rating': avg_rating,
                        'total_ratings': len(rating_values),
                        'poster': movie_data.get('Poster', 'N/A')
                    })

            # Group movies into tiers
            tiers = {'S': [], 'A': [], 'B': [], 'C': [], 'D': []}

            for movie in movies_with_ratings:
                avg = movie['average_rating']
                if avg >= 9:
                    tiers['S'].append(movie)
                elif avg >= 7:
                    tiers['A'].append(movie)
                elif avg >= 5:
                    tiers['B'].append(movie)
                elif avg >= 3:
                    tiers['C'].append(movie)
                else:
                    tiers['D'].append(movie)

            # Sort movies within each tier by rating (descending)
            for tier in tiers:
                tiers[tier].sort(key=lambda x: x['average_rating'], reverse=True)

            return tiers


    async def get_user_rating(self, guild_id: int, movie_id: str, user_id: int) -> Optional[int]:
        """
        Get a user's rating for a specific movie.

        Args:
            guild_id: Discord guild ID
            movie_id: Movie IMDb ID
            user_id: Discord user ID

        Returns:
            The user's rating (1-10) or None if not found
        """
        async with self._lock:
            guild_str = str(guild_id)
            if guild_str not in self.data.get('guilds', {}):
                return None

            rating_data = (self.data['guilds'][guild_str]
                          .get('ratings', {})
                          .get(movie_id, {})
                          .get(str(user_id)))

            return rating_data['rating'] if rating_data else None

    async def get_all_movies(self, guild_id: int) -> Dict[str, Dict[str, Any]]:
        """
        Get all movies for a guild.

        Args:
            guild_id: Discord guild ID

        Returns:
            Dictionary of all movies (keyed by IMDb ID)
        """
        async with self._lock:
            guild_str = str(guild_id)
            if guild_str not in self.data.get('guilds', {}):
                return {}

            movies = self.data['guilds'][guild_str].get('movies', {}).copy()

            # Add rating information to each movie
            for movie_id in movies:
                ratings = self.data['guilds'][guild_str].get('ratings', {}).get(movie_id, {})
                if ratings:
                    rating_values = [r['rating'] for r in ratings.values()]
                    movies[movie_id]['average_rating'] = sum(rating_values) / len(rating_values)
                    movies[movie_id]['vote_count'] = len(rating_values)
                else:
                    movies[movie_id]['average_rating'] = 0
                    movies[movie_id]['vote_count'] = 0

            return movies

    async def remove_movie(self, guild_id: int, movie_id: str) -> bool:
        """
        Remove a movie and all its ratings from a guild.

        Args:
            guild_id: Discord guild ID
            movie_id: Movie IMDb ID

        Returns:
            True if successful, False if movie not found or error occurred
        """
        async with self._lock:
            try:
                guild_str = str(guild_id)
                if guild_str not in self.data.get('guilds', {}):
                    logger.warning(f"Guild {guild_str} not found when trying to remove movie")
                    return False

                guild_data = self.data['guilds'][guild_str]

                # Check if movie exists
                if movie_id not in guild_data.get('movies', {}):
                    logger.warning(f"Movie {movie_id} not found in guild {guild_str}")
                    return False

                movie_title = guild_data['movies'][movie_id].get('Title', movie_id)

                # Remove movie data
                del guild_data['movies'][movie_id]

                # Remove all ratings for this movie
                if movie_id in guild_data.get('ratings', {}):
                    del guild_data['ratings'][movie_id]

                await asyncio.to_thread(self._save_data)
                logger.info(f"Removed movie '{movie_title}' ({movie_id}) from guild {guild_str}")
                return True
            except Exception as e:
                logger.error(f"Failed to remove movie: {e}", exc_info=True)
                return False

    async def reset_tier_list(self, guild_id: int) -> tuple:
        """
        Reset the tier list by removing all movies and ratings for a guild.

        Args:
            guild_id: Discord guild ID

        Returns:
            Tuple of (success: bool, movie_count: int)
        """
        async with self._lock:
            try:
                guild_str = str(guild_id)
                if guild_str not in self.data.get('guilds', {}):
                    logger.warning(f"Guild {guild_str} not found when trying to reset tier list")
                    return (False, 0)

                guild_data = self.data['guilds'][guild_str]

                # Count movies before deletion
                movie_count = len(guild_data.get('movies', {}))

                # Clear all movies and ratings
                guild_data['movies'] = {}
                guild_data['ratings'] = {}

                await asyncio.to_thread(self._save_data)
                logger.info(f"Reset tier list for guild {guild_str} - removed {movie_count} movies")
                return (True, movie_count)
            except Exception as e:
                logger.error(f"Failed to reset tier list: {e}", exc_info=True)
                return (False, 0)

    async def search_movies(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for movies by title.

        Args:
            query: Search query string

        Returns:
            List of matching movies
        """
        async with self._lock:
            results = []
            query_lower = query.lower()

            for movie_id, movie_data in self.data.get('movies', {}).items():
                title = movie_data.get('title', '').lower()
                if query_lower in title:
                    results.append({
                        'movie_id': movie_id,
                        **movie_data
                    })

            return results

    async def get_guild_settings(self, guild_id: int) -> Dict[str, Any]:
        """
        Get settings for a specific guild.

        Args:
            guild_id: Discord guild ID

        Returns:
            Guild settings dictionary
        """
        async with self._lock:
            if 'guilds' not in self.data:
                self.data['guilds'] = {}

            if str(guild_id) not in self.data['guilds']:
                self.data['guilds'][str(guild_id)] = {
                    'joined_at': datetime.utcnow().isoformat(),
                    'settings': {}
                }

            return self.data['guilds'][str(guild_id)]

    async def update_guild_settings(self, guild_id: int, settings: Dict[str, Any]) -> bool:
        """
        Update settings for a specific guild.

        Args:
            guild_id: Discord guild ID
            settings: Settings dictionary to update

        Returns:
            True if successful, False otherwise
        """
        async with self._lock:
            try:
                if 'guilds' not in self.data:
                    self.data['guilds'] = {}

                if str(guild_id) not in self.data['guilds']:
                    self.data['guilds'][str(guild_id)] = {
                        'joined_at': datetime.utcnow().isoformat(),
                        'settings': {}
                    }

                self.data['guilds'][str(guild_id)]['settings'].update(settings)
                await asyncio.to_thread(self._save_data)
                return True
            except Exception as e:
                logger.error(f"Failed to update guild settings: {e}")
                return False

# Convenience functions for easy importing
_global_manager = None


def get_manager() -> DataManager:
    """Get or create the global DataManager instance."""
    global _global_manager
    if _global_manager is None:
        _global_manager = DataManager()
    return _global_manager


async def add_movie(guild_id: int, movie_data: Dict[str, Any]) -> bool:
    """Add a movie to the guild's collection."""
    manager = get_manager()
    return await manager.add_movie(guild_id, movie_data)


async def add_rating(guild_id: int, imdb_id: str, user_id: int, rating: int) -> bool:
    """Add or update a user's rating for a movie."""
    manager = get_manager()
    return await manager.add_rating(guild_id, imdb_id, user_id, rating)


async def get_movie(guild_id: int, imdb_id: str) -> Optional[Dict[str, Any]]:
    """Get movie data for a specific movie in a guild."""
    manager = get_manager()
    return await manager.get_movie(guild_id, imdb_id)


async def get_user_rating(guild_id: int, imdb_id: str, user_id: int) -> Optional[int]:
    """Get a user's rating for a specific movie."""
    manager = get_manager()
    return await manager.get_user_rating(guild_id, imdb_id, user_id)


async def get_tier_list(guild_id: int) -> Dict[str, List[Dict[str, Any]]]:
    """Get all movies grouped by tier."""
    manager = get_manager()
    return await manager.get_tier_list(guild_id)


async def get_all_movies(guild_id: int) -> Dict[str, Dict[str, Any]]:
    """Get all movies for a guild."""
    manager = get_manager()
    return await manager.get_all_movies(guild_id)


async def remove_movie(guild_id: int, imdb_id: str) -> bool:
    """Remove a movie and all its ratings from a guild."""
    manager = get_manager()
    return await manager.remove_movie(guild_id, imdb_id)


async def reset_tier_list(guild_id: int) -> tuple:
    """Reset all movies and ratings for a guild."""
    manager = get_manager()
    return await manager.reset_tier_list(guild_id)
