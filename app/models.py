from typing import Optional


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
        self,
        userId: int,
        movieId: int,
        rating: float,
        timestamp: int,
        ratingId: Optional[int] = None,
    ):
        self.ratingId = ratingId
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp


class Tag:
    def __init__(
        self,
        userId: int,
        movieId: int,
        tag: str,
        timestamp: int,
        tagId: Optional[int] = None,
    ):
        self.tagId = tagId
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp
