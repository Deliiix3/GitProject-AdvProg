import uuid
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel

from app import auth, broker, data, image_analysis, results, users_db

app = FastAPI(title="Movies API")


def init_default_admin() -> None:
    users_db.init_db()
    if users_db.get_user_by_username("admin") is None:
        users_db.create_user(
            username="admin",
            hashed_password=auth.hash_password("admin123"),
            roles=["ROLE_ADMIN"],
        )


init_default_admin()


class LoginData(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    password: str
    roles: list[str] = ["ROLE_USER"]


def _paginate(items: list, limit: int, offset: int) -> list:
    end = None if limit == 0 else offset + limit
    return [item.__dict__ for item in items[offset:end]]


@app.post("/login")
def login(payload: LoginData):
    user = users_db.get_user_by_username(payload.username)
    if not user or not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = auth.create_access_token(user.username, user.roles)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    new_user: UserCreate,
    _: dict = Depends(auth.require_admin),
):
    if users_db.get_user_by_username(new_user.username) is not None:
        raise HTTPException(status_code=400, detail="User already exists")
    user = users_db.create_user(
        username=new_user.username,
        hashed_password=auth.hash_password(new_user.password),
        roles=new_user.roles,
    )
    return {"id": user.id, "username": user.username, "roles": user.roles}


@app.get("/user_details")
def user_details(current_user: dict = Depends(auth.get_current_user)):
    return current_user


@app.get("/")
def read_root(_: dict = Depends(auth.get_current_user)):
    return {"hello": "world"}


@app.get("/movies")
def get_movies(
    limit: int = Query(100, ge=0),
    offset: int = Query(0, ge=0),
    _: dict = Depends(auth.get_current_user),
):
    return _paginate(data.load_movies(), limit, offset)


@app.get("/links")
def get_links(
    limit: int = Query(100, ge=0),
    offset: int = Query(0, ge=0),
    _: dict = Depends(auth.get_current_user),
):
    return _paginate(data.load_links(), limit, offset)


@app.get("/ratings")
def get_ratings(
    limit: int = Query(100, ge=0),
    offset: int = Query(0, ge=0),
    _: dict = Depends(auth.get_current_user),
):
    return _paginate(data.load_ratings(), limit, offset)


@app.get("/tags")
def get_tags(
    limit: int = Query(100, ge=0),
    offset: int = Query(0, ge=0),
    _: dict = Depends(auth.get_current_user),
):
    return _paginate(data.load_tags(), limit, offset)


@app.get("/analyze_img_sync")
def analyze_img_sync(url: str, _: dict = Depends(auth.get_current_user)):
    try:
        return {"url": url, "people": image_analysis.count_people(url)}
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/analyze_img")
def analyze_img(url: str, _: dict = Depends(auth.get_current_user)):
    job_id = uuid.uuid4().hex
    results.create_job(job_id, url)
    try:
        broker.publish_job(job_id, url)
    except Exception as error:
        results.save_result(job_id, None, f"Brak kolejki: {error}")
        raise HTTPException(status_code=503, detail="Kolejka niedostępna")
    return {"job_id": job_id, "status": "queued"}


@app.get("/analyze_img/{job_id}")
def get_analysis(
    job_id: str, _: dict = Depends(auth.get_current_user)
) -> Optional[dict]:
    result = results.get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Nie ma takiej pracy")
    return result
