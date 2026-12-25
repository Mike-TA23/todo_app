from datetime import timezone, datetime, timedelta
from os import environ
from dotenv import load_dotenv
from fastapi import Depends, APIRouter, HTTPException, Response, Cookie
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app import schemas, crud, models
from app.database import get_db

router = APIRouter(prefix="/users", tags=["users"])

load_dotenv()
SECRET_KEY = environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("esimte")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/token", auto_error=False)

def get_password_hash(password):
    return password_hash.hash(password)
def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)

def authenticate_user(username: str, password: str, db: Session = Depends(get_db)):
    user = crud.tasks.get_user(username, db)
    if not user:
        verify_password(password, DUMMY_HASH)
        return False
    if not verify_password(password, user.password):
        return False
    return user

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str | None = Depends(oauth2_scheme), access_token: str | None = Cookie(default=None, alias="__Host-access_token"), db: Session = Depends(get_db)):
    token = token or access_token
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
    user = crud.tasks.get_user(username, db)
    if user is None:
        raise credentials_exception
    return user

@router.post("/signUp", status_code=201, response_model=schemas.UserRead)
def sign_up(user: schemas.UserCreate, db: Session=Depends(get_db)):
    user.password = password_hash.hash(user.password)
    try:
        return crud.tasks.create_user(user, db)
    except crud.tasks.UsernameAlreadyTaken as exc:
        raise HTTPException(status_code=409, detail="Username already taken")

@router.post("/token", status_code=201, response_model=schemas.Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(OAuth2PasswordRequestForm), db: Session = Depends(get_db)
):
    user = authenticate_user(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return schemas.Token(access_token=access_token, token_type="bearer")

@router.post("/login", status_code=200)
def login_with_cookie(response: Response, form_data: OAuth2PasswordRequestForm = Depends(OAuth2PasswordRequestForm), db: Session = Depends(get_db)):
    user = authenticate_user(form_data.username, form_data.password, db)
    if not user:
            raise HTTPException(
                status_code=401,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    response.set_cookie(
    key="__Host-access_token",
    value=access_token,
    secure=True,
    path="/",
    httponly=True,
    max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    samesite="strict"
    )
    return {"message": "Success"}

@router.get("/me", status_code=200, response_model=schemas.UserRead)
def read_me(current_user: models.UserModel = Depends(get_current_user)):
    return current_user