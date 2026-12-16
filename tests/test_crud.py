import pytest
from fastapi.testclient import TestClient

from app import data
from app.main import app
from app.models import Link, Movie, Rating, Tag

client = TestClient(app)


@pytest.fixture
def movies_fixture(monkeypatch):
    items = [
        Movie(1, "Toy Story (1995)", "Animation|Comedy"),
        Movie(2, "Jumanji (1995)", "Adventure|Fantasy"),
    ]
    monkeypatch.setattr(data, "load_movies", lambda: items)
    return items


@pytest.fixture
def links_fixture(monkeypatch):
    items = [
        Link(1, "0114709", 862),
        Link(2, "0113497", 8844),
    ]
    monkeypatch.setattr(data, "load_links", lambda: items)
    return items


@pytest.fixture
def ratings_fixture(monkeypatch):
    items = [
        Rating(1, 1, 4.0, 964982703, ratingId=1),
        Rating(1, 2, 3.5, 964981247, ratingId=2),
    ]
    monkeypatch.setattr(data, "load_ratings", lambda: items)
    return items


@pytest.fixture
def tags_fixture(monkeypatch):
    items = [
        Tag(2, 1, "pixar", 1445714994, tagId=1),
        Tag(2, 2, "fantasy", 1445714996, tagId=2),
    ]
    monkeypatch.setattr(data, "load_tags", lambda: items)
    return items


# --- MOVIES TESTS ---
def test_movies_get_list(movies_fixture):
    res = client.get("/movies")
    assert res.status_code == 200
    assert len(res.json()) == 2
    assert res.json()[0]["title"] == "Toy Story (1995)"


def test_movies_get_item_and_404(movies_fixture):
    res = client.get("/movies/1")
    assert res.status_code == 200
    assert res.json()["movieId"] == 1
    assert client.get("/movies/999").status_code == 404


def test_movies_post(movies_fixture):
    res = client.post("/movies", json={"title": "Matrix (1999)", "genres": "Sci-Fi"})
    assert res.status_code == 201
    assert res.json()["movieId"] == 3
    assert len(movies_fixture) == 3
    assert client.get("/movies/3").json()["title"] == "Matrix (1999)"


def test_movies_put(movies_fixture):
    res = client.put("/movies/1", json={"title": "Toy Story HD", "genres": "Animation"})
    assert res.status_code == 200
    assert res.json()["title"] == "Toy Story HD"
    assert client.get("/movies/1").json()["title"] == "Toy Story HD"
    assert client.put("/movies/999", json={"title": "X", "genres": "Y"}).status_code == 404


def test_movies_delete(movies_fixture):
    res = client.delete("/movies/1")
    assert res.status_code == 204
    assert len(movies_fixture) == 1
    assert client.get("/movies/1").status_code == 404


# --- LINKS TESTS ---
def test_links_get_list(links_fixture):
    res = client.get("/links")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_links_get_item_and_404(links_fixture):
    res = client.get("/links/1")
    assert res.status_code == 200
    assert res.json()["imdbId"] == "0114709"
    assert client.get("/links/999").status_code == 404


def test_links_post(links_fixture):
    res = client.post("/links", json={"movieId": 3, "imdbId": "0133093", "tmdbId": 603})
    assert res.status_code == 201
    assert res.json()["tmdbId"] == 603
    assert len(links_fixture) == 3


def test_links_put(links_fixture):
    res = client.put("/links/1", json={"movieId": 1, "imdbId": "9999999", "tmdbId": 100})
    assert res.status_code == 200
    assert res.json()["imdbId"] == "9999999"
    assert client.put("/links/999", json={"movieId": 999, "imdbId": "0"}).status_code == 404


def test_links_delete(links_fixture):
    res = client.delete("/links/1")
    assert res.status_code == 204
    assert len(links_fixture) == 1
    assert client.get("/links/1").status_code == 404


# --- RATINGS TESTS ---
def test_ratings_get_list(ratings_fixture):
    res = client.get("/ratings")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_ratings_get_item_and_404(ratings_fixture):
    res = client.get("/ratings/1")
    assert res.status_code == 200
    assert res.json()["rating"] == 4.0
    assert client.get("/ratings/999").status_code == 404


def test_ratings_post(ratings_fixture):
    res = client.post(
        "/ratings",
        json={"userId": 3, "movieId": 1, "rating": 5.0, "timestamp": 123456},
    )
    assert res.status_code == 201
    assert res.json()["ratingId"] == 3
    assert len(ratings_fixture) == 3


def test_ratings_put(ratings_fixture):
    res = client.put(
        "/ratings/1",
        json={"userId": 1, "movieId": 1, "rating": 5.0, "timestamp": 999999},
    )
    assert res.status_code == 200
    assert res.json()["rating"] == 5.0
    assert (
        client.put(
            "/ratings/999",
            json={"userId": 1, "movieId": 1, "rating": 1.0, "timestamp": 1},
        ).status_code
        == 404
    )


def test_ratings_delete(ratings_fixture):
    res = client.delete("/ratings/1")
    assert res.status_code == 204
    assert len(ratings_fixture) == 1
    assert client.get("/ratings/1").status_code == 404


# --- TAGS TESTS ---
def test_tags_get_list(tags_fixture):
    res = client.get("/tags")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_tags_get_item_and_404(tags_fixture):
    res = client.get("/tags/1")
    assert res.status_code == 200
    assert res.json()["tag"] == "pixar"
    assert client.get("/tags/999").status_code == 404


def test_tags_post(tags_fixture):
    res = client.post(
        "/tags",
        json={"userId": 5, "movieId": 1, "tag": "classic", "timestamp": 123456},
    )
    assert res.status_code == 201
    assert res.json()["tagId"] == 3
    assert len(tags_fixture) == 3


def test_tags_put(tags_fixture):
    res = client.put(
        "/tags/1",
        json={"userId": 2, "movieId": 1, "tag": "disney", "timestamp": 1445714999},
    )
    assert res.status_code == 200
    assert res.json()["tag"] == "disney"
    assert (
        client.put(
            "/tags/999",
            json={"userId": 1, "movieId": 1, "tag": "x", "timestamp": 1},
        ).status_code
        == 404
    )


def test_tags_delete(tags_fixture):
    res = client.delete("/tags/1")
    assert res.status_code == 204
    assert len(tags_fixture) == 1
    assert client.get("/tags/1").status_code == 404
