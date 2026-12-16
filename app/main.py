import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel

from app import broker, data, image_analysis, results
from app.models import Link, Movie, Rating, Tag

app = FastAPI(title="Movies API")


class MovieIn(BaseModel):
    movieId: Optional[int] = None
    title: str
    genres: str


class LinkIn(BaseModel):
    movieId: int
    imdbId: str
    tmdbId: Optional[int] = None


class RatingIn(BaseModel):
    ratingId: Optional[int] = None
    userId: int
    movieId: int
    rating: float
    timestamp: int


class TagIn(BaseModel):
    tagId: Optional[int] = None
    userId: int
    movieId: int
    tag: str
    timestamp: int


def _paginate(items: list, limit: int, offset: int) -> list:
    end = None if limit == 0 else offset + limit
    return [item.__dict__ for item in items[offset:end]]


@app.get("/")
def read_root():
    return {"hello": "world"}


# --- MOVIES ---
@app.get("/movies")
def get_movies(limit: int = Query(100, ge=0), offset: int = Query(0, ge=0)):
    return _paginate(data.load_movies(), limit, offset)


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    for m in data.load_movies():
        if m.movieId == movie_id:
            return m.__dict__
    raise HTTPException(status_code=404, detail="Movie not found")


@app.post("/movies", status_code=status.HTTP_201_CREATED)
def create_movie(payload: MovieIn):
    movies = data.load_movies()
    new_id = payload.movieId or (max((m.movieId for m in movies), default=0) + 1)
    if any(m.movieId == new_id for m in movies):
        raise HTTPException(status_code=400, detail="Movie ID already exists")
    movie = Movie(new_id, payload.title, payload.genres)
    movies.append(movie)
    return movie.__dict__


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, payload: MovieIn):
    for m in data.load_movies():
        if m.movieId == movie_id:
            m.title = payload.title
            m.genres = payload.genres
            return m.__dict__
    raise HTTPException(status_code=404, detail="Movie not found")


@app.delete("/movies/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(movie_id: int):
    movies = data.load_movies()
    for idx, m in enumerate(movies):
        if m.movieId == movie_id:
            movies.pop(idx)
            return
    raise HTTPException(status_code=404, detail="Movie not found")


# --- LINKS ---
@app.get("/links")
def get_links(limit: int = Query(100, ge=0), offset: int = Query(0, ge=0)):
    return _paginate(data.load_links(), limit, offset)


@app.get("/links/{movie_id}")
def get_link(movie_id: int):
    for item in data.load_links():
        if item.movieId == movie_id:
            return item.__dict__
    raise HTTPException(status_code=404, detail="Link not found")


@app.post("/links", status_code=status.HTTP_201_CREATED)
def create_link(payload: LinkIn):
    links = data.load_links()
    if any(item.movieId == payload.movieId for item in links):
        raise HTTPException(status_code=400, detail="Link already exists")
    link = Link(payload.movieId, payload.imdbId, payload.tmdbId)
    links.append(link)
    return link.__dict__


@app.put("/links/{movie_id}")
def update_link(movie_id: int, payload: LinkIn):
    for item in data.load_links():
        if item.movieId == movie_id:
            item.imdbId = payload.imdbId
            item.tmdbId = payload.tmdbId
            return item.__dict__
    raise HTTPException(status_code=404, detail="Link not found")


@app.delete("/links/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(movie_id: int):
    links = data.load_links()
    for idx, item in enumerate(links):
        if item.movieId == movie_id:
            links.pop(idx)
            return
    raise HTTPException(status_code=404, detail="Link not found")


# --- RATINGS ---
@app.get("/ratings")
def get_ratings(limit: int = Query(100, ge=0), offset: int = Query(0, ge=0)):
    return _paginate(data.load_ratings(), limit, offset)


@app.get("/ratings/{rating_id}")
def get_rating(rating_id: int):
    for item in data.load_ratings():
        if item.ratingId == rating_id:
            return item.__dict__
    raise HTTPException(status_code=404, detail="Rating not found")


@app.post("/ratings", status_code=status.HTTP_201_CREATED)
def create_rating(payload: RatingIn):
    ratings = data.load_ratings()
    new_id = payload.ratingId or (max((r.ratingId for r in ratings), default=0) + 1)
    rating = Rating(
        payload.userId, payload.movieId, payload.rating, payload.timestamp, new_id
    )
    ratings.append(rating)
    return rating.__dict__


@app.put("/ratings/{rating_id}")
def update_rating(rating_id: int, payload: RatingIn):
    for item in data.load_ratings():
        if item.ratingId == rating_id:
            item.userId = payload.userId
            item.movieId = payload.movieId
            item.rating = payload.rating
            item.timestamp = payload.timestamp
            return item.__dict__
    raise HTTPException(status_code=404, detail="Rating not found")


@app.delete("/ratings/{rating_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(rating_id: int):
    ratings = data.load_ratings()
    for idx, item in enumerate(ratings):
        if item.ratingId == rating_id:
            ratings.pop(idx)
            return
    raise HTTPException(status_code=404, detail="Rating not found")


# --- TAGS ---
@app.get("/tags")
def get_tags(limit: int = Query(100, ge=0), offset: int = Query(0, ge=0)):
    return _paginate(data.load_tags(), limit, offset)


@app.get("/tags/{tag_id}")
def get_tag(tag_id: int):
    for item in data.load_tags():
        if item.tagId == tag_id:
            return item.__dict__
    raise HTTPException(status_code=404, detail="Tag not found")


@app.post("/tags", status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagIn):
    tags = data.load_tags()
    new_id = payload.tagId or (max((t.tagId for t in tags), default=0) + 1)
    tag = Tag(payload.userId, payload.movieId, payload.tag, payload.timestamp, new_id)
    tags.append(tag)
    return tag.__dict__


@app.put("/tags/{tag_id}")
def update_tag(tag_id: int, payload: TagIn):
    for item in data.load_tags():
        if item.tagId == tag_id:
            item.userId = payload.userId
            item.movieId = payload.movieId
            item.tag = payload.tag
            item.timestamp = payload.timestamp
            return item.__dict__
    raise HTTPException(status_code=404, detail="Tag not found")


@app.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: int):
    tags = data.load_tags()
    for idx, item in enumerate(tags):
        if item.tagId == tag_id:
            tags.pop(idx)
            return
    raise HTTPException(status_code=404, detail="Tag not found")


# --- IMAGE ANALYSIS ---
@app.get("/analyze_img_sync")
def analyze_img_sync(url: str):
    try:
        return {"url": url, "people": image_analysis.count_people(url)}
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/analyze_img")
def analyze_img(url: str):
    job_id = uuid.uuid4().hex
    results.create_job(job_id, url)
    try:
        broker.publish_job(job_id, url)
    except Exception as error:
        results.save_result(job_id, None, f"Brak kolejki: {error}")
        raise HTTPException(status_code=503, detail="Kolejka niedostępna")
    return {"job_id": job_id, "status": "queued"}


@app.get("/analyze_img/{job_id}")
def get_analysis(job_id: str) -> Optional[dict]:
    result = results.get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Nie ma takiej pracy")
    return result
