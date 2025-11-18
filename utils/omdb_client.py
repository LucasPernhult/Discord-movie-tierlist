"""
OMDb API Client for fetching movie data.
Handles all interactions with the OMDb API.
"""

import os
import logging
from typing import Optional, Dict, Any
from urllib.parse import quote

import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger('MovieBot.OMDbClient')


class OMDbClient:
    """Client for interacting with the OMDb API."""

    BASE_URL = "http://www.omdbapi.com/"

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the OMDb client.

        Args:
            api_key: OMDb API key (defaults to environment variable)
        """
        self.api_key = api_key or os.getenv('OMDB_API_KEY', 'f1ed69de')
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()

    async def _ensure_session(self):
        """Ensure an aiohttp session exists."""
        if not self.session:
            self.session = aiohttp.ClientSession()

    async def search_movie(self, title: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Search for a movie by title.

        Args:
            title: Movie title to search for
            year: Optional year to narrow down the search

        Returns:
            Movie data dictionary or None if not found
        """
        await self._ensure_session()

        params = {
            'apikey': self.api_key,
            't': title,  # Search by title
            'type': 'movie',
            'plot': 'full'
        }

        if year:
            params['y'] = str(year)

        try:
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    if data.get('Response') == 'True':
                        logger.info(f"Found movie: {data.get('Title')} ({data.get('Year')})")
                        logger.debug(f"OMDb API returned data with keys: {list(data.keys())}")
                        parsed = self._parse_movie_data(data)
                        logger.info(f"Parsed movie data - imdbID: {parsed.get('imdbID')}, Title: {parsed.get('Title')}")
                        return parsed
                    else:
                        logger.warning(f"Movie not found: {title}")
                        logger.debug(f"API Error: {data.get('Error')}")
                        return None
                else:
                    logger.error(f"API request failed with status {response.status}")
                    return None
        except aiohttp.ClientError as e:
            logger.error(f"Network error while fetching movie data: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error while fetching movie data: {e}", exc_info=True)
            return None

    async def get_movie_by_id(self, imdb_id: str) -> Optional[Dict[str, Any]]:
        """
        Get movie data by IMDb ID.

        Args:
            imdb_id: IMDb ID of the movie

        Returns:
            Movie data dictionary or None if not found
        """
        await self._ensure_session()

        params = {
            'apikey': self.api_key,
            'i': imdb_id,  # Search by IMDb ID
            'plot': 'full'
        }

        try:
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    if data.get('Response') == 'True':
                        logger.info(f"Found movie by ID: {data.get('Title')}")
                        return self._parse_movie_data(data)
                    else:
                        logger.warning(f"Movie not found with ID: {imdb_id}")
                        return None
                else:
                    logger.error(f"API request failed with status {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching movie by ID: {e}")
            return None

    async def search_movies_list(self, query: str, page: int = 1) -> Optional[Dict[str, Any]]:
        """
        Search for multiple movies and get a list of results.

        Args:
            query: Search query
            page: Page number for pagination

        Returns:
            Search results dictionary or None if error
        """
        await self._ensure_session()

        params = {
            'apikey': self.api_key,
            's': query,  # Search query
            'type': 'movie',
            'page': str(page)
        }

        try:
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    if data.get('Response') == 'True':
                        logger.info(f"Found {data.get('totalResults')} results for: {query}")
                        return {
                            'results': data.get('Search', []),
                            'total_results': int(data.get('totalResults', 0)),
                            'page': page
                        }
                    else:
                        logger.warning(f"No results found for: {query}")
                        return None
                else:
                    logger.error(f"API request failed with status {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error searching movies: {e}")
            return None

    def _parse_movie_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse and clean movie data from OMDb API response.
        Preserves original OMDb field names for consistency.

        Args:
            raw_data: Raw API response data

        Returns:
            Cleaned movie data with original OMDb field names
        """
        # Return the raw data with minimal processing
        # This preserves the original OMDb API field names (Title, Year, Poster, etc.)
        parsed_data = {
            'imdbID': raw_data.get('imdbID', ''),
            'Title': raw_data.get('Title', 'Unknown'),
            'Year': raw_data.get('Year', 'N/A'),
            'Rated': raw_data.get('Rated', 'N/A'),
            'Released': raw_data.get('Released', 'N/A'),
            'Runtime': raw_data.get('Runtime', 'N/A'),
            'Genre': raw_data.get('Genre', 'N/A'),
            'Director': raw_data.get('Director', 'N/A'),
            'Writer': raw_data.get('Writer', 'N/A'),
            'Actors': raw_data.get('Actors', 'N/A'),
            'Plot': raw_data.get('Plot', 'No plot available'),
            'Language': raw_data.get('Language', 'N/A'),
            'Country': raw_data.get('Country', 'N/A'),
            'Awards': raw_data.get('Awards', 'N/A'),
            'Poster': raw_data.get('Poster', '') if raw_data.get('Poster') != 'N/A' else '',
            'Ratings': raw_data.get('Ratings', []),
            'Metascore': raw_data.get('Metascore', 'N/A'),
            'imdbRating': raw_data.get('imdbRating', 'N/A'),
            'imdbVotes': raw_data.get('imdbVotes', 'N/A'),
            'BoxOffice': raw_data.get('BoxOffice', 'N/A'),
            'Production': raw_data.get('Production', 'N/A'),
            'Website': raw_data.get('Website', 'N/A'),
            'Type': raw_data.get('Type', 'movie'),
            'Response': raw_data.get('Response', 'True'),
        }

        return parsed_data


    async def close(self):
        """Close the aiohttp session."""
        if self.session:
            await self.session.close()
            self.session = None

    async def validate_api_key(self) -> bool:
        """
        Validate that the API key is working.

        Returns:
            True if API key is valid, False otherwise
        """
        await self._ensure_session()

        # Test with a known movie
        params = {
            'apikey': self.api_key,
            't': 'The Matrix',
            'y': '1999'
        }

        try:
            async with self.session.get(self.BASE_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('Response') == 'True':
                        logger.info("OMDb API key validated successfully")
                        return True
                    elif 'Invalid API key' in data.get('Error', ''):
                        logger.error("Invalid OMDb API key")
                        return False
                    else:
                        # Other errors might not be key-related
                        logger.warning(f"API validation returned: {data.get('Error')}")
                        return True
                elif response.status == 401:
                    logger.error("OMDb API key is invalid (401 Unauthorized)")
                    return False
                else:
                    logger.warning(f"API validation returned status {response.status}")
                    return False
        except Exception as e:
            logger.error(f"Failed to validate API key: {e}")
            return False


# Convenience functions for easy importing
_global_client = None


async def get_client() -> OMDbClient:
    """Get or create the global OMDb client instance."""
    global _global_client
    if _global_client is None:
        _global_client = OMDbClient()
    return _global_client


async def search_movie(title: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """
    Convenience function to search for a movie.

    Args:
        title: Movie title to search for
        year: Optional year to narrow down the search

    Returns:
        Movie data dictionary or None if not found
    """
    client = await get_client()
    return await client.search_movie(title, year)


async def get_movie_by_id(imdb_id: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to get a movie by IMDb ID.

    Args:
        imdb_id: IMDb ID of the movie

    Returns:
        Movie data dictionary or None if not found
    """
    client = await get_client()
    return await client.get_movie_by_id(imdb_id)
