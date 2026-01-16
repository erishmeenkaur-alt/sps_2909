from fastapi import FastAPI, APIRouter, HTTPException, Query, Cookie, Response, Depends
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
import os
import logging
import warnings
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import asyncio
import requests

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Google Sheets OAuth Config
GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '')
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001')
REDIRECT_URI = f"{BASE_URL}/api/oauth/sheets/callback"
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile"
]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Scheduler for auto backup
scheduler = AsyncIOScheduler()


# ========== MODELS ==========

# User Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str = Field(default_factory=lambda: f"user_{uuid.uuid4().hex[:12]}")
    email: str
    name: str
    picture: Optional[str] = None
    role: str = "viewer"  # admin, manager, viewer
    password_hash: Optional[str] = None  # For local admin account
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: str
    name: str
    role: str = "viewer"
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    password: Optional[str] = None

# Session Models
class UserSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_token: str = Field(default_factory=lambda: f"session_{uuid.uuid4().hex}")
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Google Sheets Token
class GoogleSheetsToken(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str
    access_token: str
    refresh_token: Optional[str] = None
    expires_at: datetime
    token_uri: str
    client_id: str
    client_secret: str

# Backup Config
class BackupConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str
    auto_backup_enabled: bool = False
    backup_interval_hours: int = 12
    spreadsheet_id: Optional[str] = None
    last_backup_at: Optional[datetime] = None

class BackupConfigUpdate(BaseModel):
    auto_backup_enabled: Optional[bool] = None
    backup_interval_hours: Optional[int] = None
    spreadsheet_id: Optional[str] = None

# Product Models (Master Data)
class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_name: str
    category: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class ProductCreate(BaseModel):
    product_name: str
    category: str

class ProductUpdate(BaseModel):
    product_name: Optional[str] = None
    category: Optional[str] = None

# Vendor Models (Master Data)
class Vendor(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    vendor_name: str
    contact: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class VendorCreate(BaseModel):
    vendor_name: str
    contact: Optional[str] = None

class VendorUpdate(BaseModel):
    vendor_name: Optional[str] = None
    contact: Optional[str] = None

# Transaction Models
class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    product_name: str
    vendor_id: str
    vendor_name: str
    transaction_type: str  # 'in' or 'out'
    quantity: float  # in kg
    transaction_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None
    created_by: str

class TransactionCreate(BaseModel):
    product_id: str
    vendor_id: str
    transaction_type: str
    quantity: float = Field(gt=0)
    notes: Optional[str] = None


# ========== AUTH HELPERS ==========

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

async def get_current_user(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = None
) -> User:
    token = session_token
    if not token and authorization:
        token = authorization.replace("Bearer ", "")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    expires_at = session["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        await db.user_sessions.delete_one({"session_token": token})
        raise HTTPException(status_code=401, detail="Session expired")
    
    user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if isinstance(user.get('created_at'), str):
        user['created_at'] = datetime.fromisoformat(user['created_at'])
    
    return User(**user)

def require_role(required_role: str):
    async def role_checker(current_user: User = Depends(get_current_user)):
        role_hierarchy = {"viewer": 0, "manager": 1, "admin": 2}
        user_level = role_hierarchy.get(current_user.role, -1)
        required_level = role_hierarchy.get(required_role, 999)
        
        if user_level < required_level:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker


# ========== INITIALIZATION ==========

@app.on_event("startup")
async def startup_event():
    # Create default admin user if doesn't exist
    admin_exists = await db.users.find_one({"email": "pawandeep"})
    if not admin_exists:
        admin_user = User(
            email="pawandeep",
            name="Admin User",
            role="admin",
            password_hash=hash_password("Rasleen@123")
        )
        doc = admin_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        logging.info("Default admin user created")
    
    # Start backup scheduler
    scheduler.start()
    logging.info("Backup scheduler started")


# ========== AUTH ROUTES ==========

@api_router.post("/auth/login")
async def login(email: str, password: str, response: Response):
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user or not user.get('password_hash'):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create session
    session = UserSession(
        user_id=user['user_id'],
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    doc = session.model_dump()
    doc['expires_at'] = doc['expires_at'].isoformat()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.user_sessions.insert_one(doc)
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session.session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7*24*60*60
    )
    
    if isinstance(user.get('created_at'), str):
        user['created_at'] = datetime.fromisoformat(user['created_at'])
    
    return {
        "user": User(**user),
        "session_token": session.session_token
    }

@api_router.post("/auth/google/session")
async def process_google_session(session_id: str, response: Response):
    # Exchange session_id for user data
    headers = {"X-Session-ID": session_id}
    resp = requests.get(
        "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
        headers=headers
    )
    
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    data = resp.json()
    
    # Find or create user
    user_doc = await db.users.find_one({"email": data['email']}, {"_id": 0})
    if not user_doc:
        # Create new user with viewer role by default
        new_user = User(
            email=data['email'],
            name=data['name'],
            picture=data.get('picture'),
            role="viewer"
        )
        doc = new_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        user_doc = doc
    
    # Create session
    session = UserSession(
        user_id=user_doc['user_id'],
        session_token=data['session_token'],
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    doc = session.model_dump()
    doc['expires_at'] = doc['expires_at'].isoformat()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.user_sessions.insert_one(doc)
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session.session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7*24*60*60
    )
    
    if isinstance(user_doc.get('created_at'), str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    return {
        "user": User(**user_doc),
        "session_token": session.session_token
    }

@api_router.get("/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@api_router.post("/auth/logout")
async def logout(response: Response, current_user: User = Depends(get_current_user), session_token: Optional[str] = Cookie(None)):
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    response.delete_cookie("session_token", path="/")
    return {"message": "Logged out successfully"}


# Continued in next part...