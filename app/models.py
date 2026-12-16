from typing import Optional


class User:
    def __init__(
        self,
        username: str,
        hashed_password: str,
        roles: list[str],
        id: Optional[int] = None,
    ):
        self.id = id
        self.username = username
        self.hashed_password = hashed_password
        self.roles = roles


class Movie:
    def __init__(self, movieId: int, title: str, genres: str):
        self.movieId = movieId
        self.title = title
        self.genres = genres


class Link:
    def __init__(self, movieId: int, imdbId: str, tmdbId: Optional[int]):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId


class Rating:
    def __init__(
        self, userId: int, movieId: int, rating: float, timestamp: int
    ):
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp


class Tag:
    def __init__(self, userId: int, movieId: int, tag: str, timestamp: int):
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp
