from fastapi import FastAPI, APIRouter, HTTPException, Query, Cookie, Response, Depends
from fastapi.responses import RedirectResponse, FileResponse, StreamingResponse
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
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
import random
import string
import json
import subprocess
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import asyncio
import requests
import resend
import io
import zipfile
from bson import json_util
from bson.json_util import CANONICAL_JSON_OPTIONS
import pytz

ROOT_DIR = Path(__file__).parent
BACKUPS_DIR = ROOT_DIR / 'backups'
BACKUPS_DIR.mkdir(exist_ok=True)
load_dotenv(ROOT_DIR / '.env')

# Resend Email Config
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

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


# ========== HEALTH CHECK ENDPOINT ==========
# Required for Kubernetes health probes in production deployment

@app.get("/health")
async def health_check():
    """Health check endpoint for Kubernetes liveness/readiness probes"""
    try:
        # Verify MongoDB connection is alive
        await client.admin.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logging.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}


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
    is_active: bool = True  # Enable/disable user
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
    is_active: Optional[bool] = None

# Warehouse Models
class Warehouse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    warehouse_name: str
    location: Optional[str] = None
    is_active: bool = True  # Enable/disable warehouse
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class WarehouseCreate(BaseModel):
    warehouse_name: str
    location: Optional[str] = None

class WarehouseUpdate(BaseModel):
    warehouse_name: Optional[str] = None
    location: Optional[str] = None
    is_active: Optional[bool] = None

# User-Warehouse Assignment
class UserWarehouseAssignment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    user_id: str
    warehouse_ids: List[str] = []

# Session Models (updated to include warehouse)
class UserSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    current_warehouse: Optional[str] = None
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
    warehouse: str = "Main Warehouse"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class ProductCreate(BaseModel):
    product_name: str
    category: str
    warehouse: str = "Main Warehouse"

class ProductUpdate(BaseModel):
    product_name: Optional[str] = None
    category: Optional[str] = None
    warehouse: Optional[str] = None

# Category Master Model
class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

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

# Transaction Models (with Logistics)
class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    product_name: str
    vendor_id: str
    vendor_name: str
    transaction_type: str  # 'in' or 'out'
    quantity: float  # in kg
    rate: Optional[float] = 0.0  # Rate per kg
    amount: Optional[float] = 0.0  # Total amount
    transaction_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None
    # Logistics fields
    driver_name: Optional[str] = None
    driver_contact: Optional[str] = None
    vehicle_number: Optional[str] = None
    warehouse: Optional[str] = None  # Warehouse field for filtering
    manufacturing_batch_id: Optional[str] = None  # Link to manufacturing batch for proper tracking
    created_by: str
    # Edit tracking
    is_edited: bool = False
    edit_history: List[dict] = []  # [{edited_by, edit_date, original_values, new_values}]
    last_edited_by: Optional[str] = None
    last_edited_at: Optional[datetime] = None

class TransactionCreate(BaseModel):
    product_id: str
    vendor_id: str
    transaction_type: str
    quantity: float = Field(gt=0)
    rate: Optional[float] = 0.0
    notes: Optional[str] = None
    # Logistics fields (mandatory)
    driver_name: str
    driver_contact: str
    vehicle_number: str

class TransactionUpdate(BaseModel):
    product_id: Optional[str] = None
    vendor_id: Optional[str] = None
    transaction_type: Optional[str] = None
    quantity: Optional[float] = None
    rate: Optional[float] = None
    notes: Optional[str] = None
    driver_name: Optional[str] = None
    driver_contact: Optional[str] = None
    vehicle_number: Optional[str] = None
    transaction_date: Optional[str] = None  # ISO format string

# Archive Model
class ArchivedItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    original_id: str  # Original item ID
    item_type: str  # 'product', 'vendor', 'category'
    item_data: dict  # Complete original data
    archived_by: str
    archived_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    warehouse: Optional[str] = None
    reason: Optional[str] = None

# Opening Stock Model
class OpeningStock(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    warehouse: str
    quantity: float = 0.0  # in kg
    as_of_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class OpeningStockCreate(BaseModel):
    product_id: str
    warehouse: str
    quantity: float = Field(ge=0)

class OpeningStockUpdate(BaseModel):
    quantity: float = Field(ge=0)


# Manufacturing/Processing Models
class ManufacturingInput(BaseModel):
    product_id: str
    product_name: str
    quantity: float  # quantity used

class ManufacturingBatch(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    batch_number: str
    warehouse: str
    # Input materials
    inputs: List[ManufacturingInput]
    # Output product
    output_product_id: str
    output_product_name: str
    output_quantity: float
    # Process loss/shortage
    process_loss: float = 0.0
    process_loss_notes: Optional[str] = None
    # Metadata
    batch_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "completed"  # pending, completed, cancelled
    created_by: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ManufacturingBatchCreate(BaseModel):
    inputs: List[dict]  # [{product_id, quantity}]
    output_product_id: str
    output_quantity: float
    process_loss: float = 0.0
    process_loss_notes: Optional[str] = None

class ManufacturingBatchUpdate(BaseModel):
    inputs: Optional[List[dict]] = None  # [{product_id, quantity}]
    output_product_id: Optional[str] = None
    output_quantity: Optional[float] = None
    process_loss: Optional[float] = None
    process_loss_notes: Optional[str] = None


# ========== AUDIT LOG MODELS ==========

class AuditLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    user_name: str
    user_role: str
    action: str  # login, logout, create, update, delete, view
    resource_type: str  # user, product, transaction, manufacturing, warehouse, etc.
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    details: Optional[str] = None  # JSON string of changes or additional info
    ip_address: Optional[str] = None
    warehouse: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ========== PASSWORD RESET MODELS ==========

class PasswordResetRequest(BaseModel):
    email: str

class PasswordResetVerify(BaseModel):
    email: str
    code: str
    new_password: str

class PasswordResetToken(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    code: str  # 6-digit code
    expires_at: datetime
    used: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ========== LOCAL BACKUP MODELS ==========

class LocalBackup(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    file_path: str
    file_size: int  # in bytes
    backup_type: str = "manual"  # manual, scheduled
    collections_backed_up: List[str]
    record_counts: dict  # {collection_name: count}
    created_by: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None


# ========== CHALLAN MODELS ==========

class ChallanItem(BaseModel):
    product_id: str
    product_name: str
    category: Optional[str] = None
    quantity: float
    unit: str = "kg"
    rate: float = 0.0
    amount: float = 0.0
    sku: Optional[str] = None
    transaction_id: Optional[str] = None

class Challan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    challan_number: str
    from_warehouse: str
    from_location: Optional[str] = None
    to_name: str
    to_address: Optional[str] = None
    to_phone: Optional[str] = None
    to_gst: Optional[str] = None
    # Transport details
    vehicle_number: Optional[str] = None
    driver_name: Optional[str] = None
    driver_phone: Optional[str] = None
    # Items
    items: List[ChallanItem]
    total_quantity: float
    total_amount: float = 0.0
    # Metadata
    challan_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    transaction_ids: List[str] = []  # Linked transaction IDs
    page_size: str = "A4"  # A4, A3, POS
    status: str = "saved"  # saved, printed
    notes: Optional[str] = None
    created_by: str
    warehouse: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChallanCreate(BaseModel):
    from_warehouse: str
    from_location: Optional[str] = None
    to_name: str
    to_address: Optional[str] = None
    to_phone: Optional[str] = None
    to_gst: Optional[str] = None
    vehicle_number: Optional[str] = None
    driver_name: Optional[str] = None
    driver_phone: Optional[str] = None
    items: List[dict]  # [{product_id, product_name, category, quantity, rate, amount, unit, sku, transaction_id}]
    transaction_ids: List[str] = []
    page_size: str = "A4"
    notes: Optional[str] = None
    total_quantity: float = 0.0
    total_amount: float = 0.0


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

async def get_current_warehouse(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = None
) -> str:
    """Get the current warehouse from user session"""
    token = session_token
    if not token and authorization:
        token = authorization.replace("Bearer ", "")
    
    if not token:
        return "Main Warehouse"
    
    session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session:
        return "Main Warehouse"
    
    return session.get("current_warehouse", "Main Warehouse")

def require_role(required_role: str):
    async def role_checker(current_user: User = Depends(get_current_user)):
        role_hierarchy = {"viewer": 0, "manager": 1, "admin": 2}
        user_level = role_hierarchy.get(current_user.role, -1)
        required_level = role_hierarchy.get(required_role, 999)
        
        if user_level < required_level:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker


# ========== AUDIT LOG HELPER ==========

async def log_audit(
    user: User,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    resource_name: Optional[str] = None,
    details: Optional[dict] = None,
    warehouse: Optional[str] = None
):
    """Log user activity for audit trail"""
    try:
        log_entry = {
            "id": str(uuid.uuid4()),
            "user_id": user.user_id,
            "user_name": user.name,
            "user_role": user.role,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "resource_name": resource_name,
            "details": json.dumps(details) if details else None,
            "warehouse": warehouse,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await db.audit_logs.insert_one(log_entry)
    except Exception as e:
        logging.error(f"Failed to log audit: {e}")


# ========== INITIALIZATION ==========

@app.on_event("startup")
async def startup_event():
    # Create default admin user if doesn't exist
    admin_exists = await db.users.find_one({"email": "pawandeep"})
    if not admin_exists:
        # Get admin password from environment variable or use default (for initial setup only)
        default_admin_password = os.environ.get("DEFAULT_ADMIN_PASSWORD", "Rasleen@123")
        admin_user = User(
            email="pawandeep",
            name="Admin User",
            role="admin",
            password_hash=hash_password(default_admin_password)
        )
        doc = admin_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        logging.info("Default admin user created")
    
    # Create default categories if none exist
    categories_exist = await db.categories.find_one({})
    if not categories_exist:
        default_categories = [
            {"name": "Millets", "description": "Millet grains like Ragi, Bajra, Jowar"},
            {"name": "Flours", "description": "Flour products like Wheat Flour, Rice Flour"},
            {"name": "Grains", "description": "Grain products like Wheat, Rice"},
            {"name": "Pulses", "description": "Pulses like Moong Dal, Chana Dal"},
            {"name": "Oil", "description": "Cooking oils and edible oils"},
            {"name": "Spices", "description": "Spices and condiments"},
            {"name": "Finished Goods", "description": "Processed/manufactured products"}
        ]
        for cat in default_categories:
            cat_obj = Category(
                name=cat['name'],
                description=cat['description'],
                created_by="system"
            )
            doc = cat_obj.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            await db.categories.insert_one(doc)
        logging.info("Default categories created")
    
    # Start backup scheduler
    scheduler.start()
    logging.info("Backup scheduler started")


# ========== AUTH ROUTES ==========

@api_router.post("/auth/login")
async def login(email: str, password: str, warehouse: str, response: Response):
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user or not user.get('password_hash'):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Check if user is active
    if not user.get('is_active', True):
        raise HTTPException(status_code=403, detail="Your account has been disabled. Contact administrator.")
    
    # Check if warehouse is active
    warehouse_doc = await db.warehouses.find_one({"warehouse_name": warehouse}, {"_id": 0})
    if warehouse_doc and not warehouse_doc.get('is_active', True):
        raise HTTPException(status_code=403, detail="This warehouse is currently disabled.")
    
    # Check if user has access to this warehouse (admins have access to all)
    if user['role'] != 'admin':
        user_warehouses = await db.user_warehouses.find_one({"user_id": user['user_id']}, {"_id": 0})
        if user_warehouses and user_warehouses.get('warehouse_ids'):
            # Get warehouse names from IDs
            warehouse_docs = await db.warehouses.find(
                {"id": {"$in": user_warehouses['warehouse_ids']}},
                {"_id": 0}
            ).to_list(1000)
            allowed_warehouses = [w['warehouse_name'] for w in warehouse_docs]
            if warehouse not in allowed_warehouses:
                raise HTTPException(status_code=403, detail="You don't have access to this warehouse")
        else:
            # No warehouses assigned - deny access
            raise HTTPException(status_code=403, detail="You don't have access to this warehouse")
    
    # Create session with warehouse
    session = UserSession(
        user_id=user['user_id'],
        current_warehouse=warehouse,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    doc = session.model_dump()
    doc['expires_at'] = doc['expires_at'].isoformat()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.user_sessions.insert_one(doc)
    
    # Save user's last used warehouse preference
    await db.user_preferences.update_one(
        {"user_id": user['user_id']},
        {"$set": {
            "user_id": user['user_id'],
            "last_warehouse": warehouse,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        upsert=True
    )
    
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
    
    # Log audit for login
    user_obj = User(**user)
    await log_audit(
        user=user_obj,
        action="login",
        resource_type="session",
        details={"warehouse": warehouse}
    )
    
    return {
        "user": user_obj,
        "session_token": session.session_token,
        "warehouse": warehouse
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
async def get_me(current_user: User = Depends(get_current_user), session_token: Optional[str] = Cookie(None)):
    # Get current warehouse from session
    if session_token:
        session = await db.user_sessions.find_one({"session_token": session_token}, {"_id": 0})
        if session:
            return {
                **current_user.model_dump(),
                "current_warehouse": session.get("current_warehouse")
            }
    return current_user

@api_router.get("/auth/user-warehouses/{email}")
async def get_user_warehouses(email: str):
    """Get warehouses available to a user (for login dropdown)"""
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Admin can access all warehouses
    if user['role'] == 'admin':
        warehouses = await db.warehouses.find({}, {"_id": 0}).to_list(1000)
        return [w['warehouse_name'] for w in warehouses] if warehouses else ['Main Warehouse']
    
    # Other users get their assigned warehouses
    user_warehouses = await db.user_warehouses.find_one({"user_id": user['user_id']}, {"_id": 0})
    if not user_warehouses or not user_warehouses.get('warehouse_ids'):
        return ['Main Warehouse']
    
    # Get warehouse names from IDs
    warehouse_docs = await db.warehouses.find(
        {"id": {"$in": user_warehouses['warehouse_ids']}},
        {"_id": 0}
    ).to_list(1000)
    
    return [w['warehouse_name'] for w in warehouse_docs] if warehouse_docs else ['Main Warehouse']

@api_router.post("/auth/logout")
async def logout(response: Response, current_user: User = Depends(get_current_user), session_token: Optional[str] = Cookie(None)):
    # Log audit for logout
    await log_audit(
        user=current_user,
        action="logout",
        resource_type="session"
    )
    
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    response.delete_cookie("session_token", path="/")
    return {"message": "Logged out successfully"}


# ========== PASSWORD RESET ROUTES ==========

@api_router.post("/auth/forgot-password")
async def forgot_password(request: PasswordResetRequest):
    """Send password reset code to user's email"""
    # Find user by email
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    if not user:
        # Don't reveal if user exists or not for security
        return {"message": "If the email exists, a reset code has been sent"}
    
    # Generate 6-digit code
    code = ''.join(random.choices(string.digits, k=6))
    
    # Store reset token
    reset_token = {
        "id": str(uuid.uuid4()),
        "email": request.email,
        "code": code,
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(),
        "used": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Delete any existing tokens for this email
    await db.password_reset_tokens.delete_many({"email": request.email})
    await db.password_reset_tokens.insert_one(reset_token)
    
    # Send email with code
    if RESEND_API_KEY:
        try:
            email_html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background: linear-gradient(135deg, #4d7c0f 0%, #65a30d 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
                    <h1 style="color: white; margin: 0; font-size: 24px;">SPS GROUPS</h1>
                    <p style="color: #d1fae5; margin: 10px 0 0 0;">Inventory Management System</p>
                </div>
                <div style="background: #ffffff; padding: 30px; border: 1px solid #e5e7eb; border-top: none; border-radius: 0 0 8px 8px;">
                    <h2 style="color: #1f2937; margin-top: 0;">Password Reset Request</h2>
                    <p style="color: #4b5563;">Hello {user.get('name', 'User')},</p>
                    <p style="color: #4b5563;">You have requested to reset your password. Use the following code to proceed:</p>
                    <div style="background: #f3f4f6; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0;">
                        <span style="font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #4d7c0f;">{code}</span>
                    </div>
                    <p style="color: #6b7280; font-size: 14px;">This code will expire in 15 minutes.</p>
                    <p style="color: #6b7280; font-size: 14px;">If you didn't request this, please ignore this email.</p>
                    <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    <p style="color: #9ca3af; font-size: 12px; text-align: center;">
                        © {datetime.now().year} S.P Singh and Sons. All rights reserved.
                    </p>
                </div>
            </div>
            """
            
            params = {
                "from": SENDER_EMAIL,
                "to": [request.email],
                "subject": "Password Reset Code - SPS Groups",
                "html": email_html
            }
            
            await asyncio.to_thread(resend.Emails.send, params)
            logging.info(f"Password reset email sent to {request.email}")
        except Exception as e:
            logging.error(f"Failed to send reset email: {e}")
            # Still return success to not reveal email existence
    else:
        logging.warning("RESEND_API_KEY not configured - email not sent")
    
    return {"message": "If the email exists, a reset code has been sent"}

@api_router.post("/auth/verify-reset-code")
async def verify_reset_code(request: PasswordResetVerify):
    """Verify reset code and update password"""
    # Find valid token
    token = await db.password_reset_tokens.find_one({
        "email": request.email,
        "code": request.code,
        "used": False
    }, {"_id": 0})
    
    if not token:
        raise HTTPException(status_code=400, detail="Invalid or expired reset code")
    
    # Check expiration
    expires_at = datetime.fromisoformat(token["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired")
    
    # Update password
    new_hash = hash_password(request.new_password)
    result = await db.users.update_one(
        {"email": request.email},
        {"$set": {"password_hash": new_hash}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Mark token as used
    await db.password_reset_tokens.update_one(
        {"id": token["id"]},
        {"$set": {"used": True}}
    )
    
    return {"message": "Password updated successfully"}


# Continued in next part...
# ========== WAREHOUSE MANAGEMENT (Admin Only) ==========

@api_router.post("/admin/warehouses", response_model=Warehouse)
async def create_warehouse(
    warehouse: WarehouseCreate,
    current_user: User = Depends(require_role("admin"))
):
    # Check if warehouse exists
    existing = await db.warehouses.find_one({"warehouse_name": warehouse.warehouse_name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Warehouse with this name already exists")
    
    warehouse_obj = Warehouse(**warehouse.model_dump(), created_by=current_user.user_id)
    doc = warehouse_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.warehouses.insert_one(doc)
    return warehouse_obj

@api_router.get("/admin/warehouses", response_model=List[Warehouse])
async def get_all_warehouses(current_user: User = Depends(require_role("admin"))):
    warehouses = await db.warehouses.find({}, {"_id": 0}).to_list(1000)
    for wh in warehouses:
        if isinstance(wh.get('created_at'), str):
            wh['created_at'] = datetime.fromisoformat(wh['created_at'])
    return warehouses

@api_router.get("/admin/warehouses/list")
async def get_warehouses_list(current_user: User = Depends(get_current_user)):
    """Get all warehouses with full details for challan printing"""
    warehouses = await db.warehouses.find({}, {"_id": 0}).to_list(1000)
    return [
        {
            "id": wh.get("id"),
            "warehouse_name": wh.get("warehouse_name"),
            "location": wh.get("location", ""),
            "address": f"{wh.get('warehouse_name')}, {wh.get('location', 'Amritsar')}"
        }
        for wh in warehouses
    ]


# ========== USER PREFERENCES ==========

@api_router.get("/user/preferences")
async def get_user_preferences(current_user: User = Depends(get_current_user)):
    """Get user preferences including last used warehouse"""
    prefs = await db.user_preferences.find_one({"user_id": current_user.user_id}, {"_id": 0})
    return prefs or {"user_id": current_user.user_id, "last_warehouse": None}


@api_router.put("/user/preferences")
async def update_user_preferences(
    last_warehouse: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Update user preferences"""
    update_data = {"user_id": current_user.user_id, "updated_at": datetime.now(timezone.utc).isoformat()}
    if last_warehouse:
        update_data["last_warehouse"] = last_warehouse
    
    await db.user_preferences.update_one(
        {"user_id": current_user.user_id},
        {"$set": update_data},
        upsert=True
    )
    return {"message": "Preferences updated", "last_warehouse": last_warehouse}


# ========== ALL-WAREHOUSE DATA ENDPOINTS ==========

@api_router.get("/reports/all-warehouses/inventory")
async def get_all_warehouses_inventory(current_user: User = Depends(get_current_user)):
    """Get inventory data across all warehouses"""
    # Only allow admin and managers
    if current_user.role not in ['admin', 'manager']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get all transactions grouped by product across all warehouses
    pipeline = [
        {"$group": {
            "_id": {"product_id": "$product_id", "warehouse": "$warehouse"},
            "product_name": {"$first": "$product_name"},
            "total_in": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "in"]}, "$quantity", 0]}},
            "total_out": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "out"]}, "$quantity", 0]}}
        }},
        {"$project": {
            "_id": 0,
            "product_id": "$_id.product_id",
            "warehouse": "$_id.warehouse",
            "product_name": 1,
            "total_in": 1,
            "total_out": 1,
            "current_stock": {"$subtract": ["$total_in", "$total_out"]}
        }},
        {"$sort": {"warehouse": 1, "product_name": 1}}
    ]
    
    result = await db.transactions.aggregate(pipeline).to_list(10000)
    
    # Add opening stock
    for item in result:
        opening = await db.opening_stock.find_one(
            {"product_id": item["product_id"], "warehouse": item["warehouse"]},
            {"_id": 0}
        )
        item["opening_stock"] = opening.get("quantity", 0) if opening else 0
        item["current_stock"] = item["opening_stock"] + item["total_in"] - item["total_out"]
    
    return result


@api_router.get("/reports/all-warehouses/transactions")
async def get_all_warehouses_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = Query(500, ge=1, le=5000),
    current_user: User = Depends(get_current_user)
):
    """Get transactions across all warehouses"""
    if current_user.role not in ['admin', 'manager']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    query = {}
    if start_date:
        query["transaction_date"] = {"$gte": start_date}
    if end_date:
        if "transaction_date" not in query:
            query["transaction_date"] = {}
        query["transaction_date"]["$lte"] = end_date + "T23:59:59"
    
    transactions = await db.transactions.find(query, {"_id": 0}).sort("transaction_date", -1).limit(limit).to_list(limit)
    return transactions


@api_router.get("/reports/all-warehouses/summary")
async def get_all_warehouses_summary(current_user: User = Depends(get_current_user)):
    """Get summary statistics across all warehouses"""
    if current_user.role not in ['admin', 'manager']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get warehouse-wise summary
    pipeline = [
        {"$group": {
            "_id": "$warehouse",
            "total_in": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "in"]}, "$quantity", 0]}},
            "total_out": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "out"]}, "$quantity", 0]}},
            "transaction_count": {"$sum": 1}
        }},
        {"$project": {
            "_id": 0,
            "warehouse": "$_id",
            "total_in": 1,
            "total_out": 1,
            "transaction_count": 1,
            "net_stock": {"$subtract": ["$total_in", "$total_out"]}
        }},
        {"$sort": {"warehouse": 1}}
    ]
    
    warehouse_summary = await db.transactions.aggregate(pipeline).to_list(100)
    
    # Get opening stock per warehouse
    for ws in warehouse_summary:
        opening_pipeline = [
            {"$match": {"warehouse": ws["warehouse"]}},
            {"$group": {"_id": None, "total": {"$sum": "$quantity"}}}
        ]
        opening_result = await db.opening_stock.aggregate(opening_pipeline).to_list(1)
        ws["opening_stock"] = opening_result[0]["total"] if opening_result else 0
        ws["current_stock"] = ws["opening_stock"] + ws["total_in"] - ws["total_out"]
    
    # Calculate totals
    totals = {
        "total_warehouses": len(warehouse_summary),
        "total_transactions": sum(ws["transaction_count"] for ws in warehouse_summary),
        "total_stock_in": sum(ws["total_in"] for ws in warehouse_summary),
        "total_stock_out": sum(ws["total_out"] for ws in warehouse_summary),
        "total_opening_stock": sum(ws["opening_stock"] for ws in warehouse_summary),
        "total_current_stock": sum(ws["current_stock"] for ws in warehouse_summary)
    }
    
    return {
        "warehouses": warehouse_summary,
        "totals": totals
    }


@api_router.delete("/admin/warehouses/{warehouse_id}")
async def delete_warehouse(
    warehouse_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Delete a warehouse - BLOCKED if any transactions exist"""
    warehouse = await db.warehouses.find_one({"id": warehouse_id}, {"_id": 0})
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    
    warehouse_name = warehouse['warehouse_name']
    
    # Check for transactions in this warehouse
    trans_count = await db.transactions.count_documents({"warehouse": warehouse_name})
    if trans_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete warehouse '{warehouse_name}'. {trans_count} transaction(s) exist. Use 'Disable' instead to prevent new transactions while preserving history."
        )
    
    # Check for manufacturing batches
    mfg_count = await db.manufacturing_batches.count_documents({"warehouse": warehouse_name})
    if mfg_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete warehouse '{warehouse_name}'. {mfg_count} manufacturing batch(es) exist. Use 'Disable' instead."
        )
    
    # Check for products assigned to this warehouse
    product_count = await db.products.count_documents({"warehouse": warehouse_name})
    if product_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete warehouse '{warehouse_name}'. {product_count} product(s) are assigned. Reassign or delete products first."
        )
    
    # Log audit
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="warehouse",
        resource_id=warehouse_id,
        resource_name=warehouse_name
    )
    
    result = await db.warehouses.delete_one({"id": warehouse_id})
    return {"message": "Warehouse deleted successfully"}

@api_router.patch("/admin/warehouses/{warehouse_id}/status")
async def toggle_warehouse_status(
    warehouse_id: str,
    is_active: bool,
    current_user: User = Depends(require_role("admin"))
):
    """Enable or disable a warehouse"""
    warehouse = await db.warehouses.find_one({"id": warehouse_id}, {"_id": 0})
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    
    await db.warehouses.update_one(
        {"id": warehouse_id},
        {"$set": {"is_active": is_active}}
    )
    
    # Log audit
    await log_audit(
        user=current_user,
        action="update",
        resource_type="warehouse",
        resource_id=warehouse_id,
        resource_name=warehouse['warehouse_name'],
        details={"is_active": is_active, "action": "enabled" if is_active else "disabled"}
    )
    
    status = "enabled" if is_active else "disabled"
    return {"message": f"Warehouse '{warehouse['warehouse_name']}' has been {status}"}

@api_router.post("/admin/warehouses/{warehouse_name}/reset")
async def reset_warehouse_transactions(
    warehouse_name: str,
    password: str = Query(..., description="Admin password for verification"),
    current_user: User = Depends(require_role("admin"))
):
    """Reset all transactions for a warehouse (Admin only, requires password verification)"""
    # Verify admin password
    user = await db.users.find_one({"user_id": current_user.user_id}, {"_id": 0})
    if not user or not verify_password(password, user.get('password_hash', '')):
        raise HTTPException(status_code=401, detail="Invalid password")
    
    # Get all products in this warehouse
    warehouse_products = await db.products.find({"warehouse": warehouse_name}, {"_id": 0}).to_list(1000)
    product_ids = [p['id'] for p in warehouse_products]
    
    if not product_ids:
        raise HTTPException(status_code=404, detail="No products found in this warehouse")
    
    # Delete all transactions for these products
    trans_result = await db.transactions.delete_many({"product_id": {"$in": product_ids}})
    
    # Reset opening stock to zero for this warehouse
    await db.opening_stock.update_many(
        {"warehouse": warehouse_name},
        {"$set": {"quantity": 0, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Delete manufacturing batches for this warehouse
    await db.manufacturing_batches.delete_many({"warehouse": warehouse_name})
    
    return {
        "message": f"Warehouse '{warehouse_name}' has been reset",
        "transactions_deleted": trans_result.deleted_count,
        "products_affected": len(product_ids)
    }

@api_router.post("/admin/user-warehouses")
async def assign_user_warehouses(
    user_id: str,
    warehouse_ids: List[str],
    current_user: User = Depends(require_role("admin"))
):
    """Assign warehouses to a user"""
    await db.user_warehouses.update_one(
        {"user_id": user_id},
        {"$set": {"warehouse_ids": warehouse_ids}},
        upsert=True
    )
    return {"message": "Warehouses assigned successfully"}

@api_router.get("/admin/user-warehouses/{user_id}")
async def get_user_warehouse_assignments(
    user_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Get warehouse assignments for a user"""
    assignment = await db.user_warehouses.find_one({"user_id": user_id}, {"_id": 0})
    if not assignment:
        return {"user_id": user_id, "warehouse_ids": []}
    return assignment


# ========== USER MANAGEMENT (Admin Only) ==========

@api_router.post("/users", response_model=User)
async def create_user(
    user: UserCreate,
    current_user: User = Depends(require_role("admin"))
):
    # Check if user exists
    existing = await db.users.find_one({"email": user.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    new_user = User(
        email=user.email,
        name=user.name,
        role=user.role,
        password_hash=hash_password(user.password)
    )
    doc = new_user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc)
    return new_user

@api_router.get("/users", response_model=List[User])
async def get_users(current_user: User = Depends(require_role("admin"))):
    users = await db.users.find({}, {"_id": 0}).to_list(1000)
    for user in users:
        if isinstance(user.get('created_at'), str):
            user['created_at'] = datetime.fromisoformat(user['created_at'])
    return users

@api_router.put("/users/{user_id}", response_model=User)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_user: User = Depends(require_role("admin"))
):
    existing = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_data = {k: v for k, v in user_update.model_dump().items() if v is not None}
    if 'password' in update_data:
        update_data['password_hash'] = hash_password(update_data.pop('password'))
    
    # Track if status changed for logging
    status_changed = 'is_active' in update_data and update_data['is_active'] != existing.get('is_active', True)
    
    if update_data:
        await db.users.update_one({"user_id": user_id}, {"$set": update_data})
    
    # Log audit for status change
    if status_changed:
        await log_audit(
            user=current_user,
            action="update",
            resource_type="user",
            resource_id=user_id,
            resource_name=existing.get('name'),
            details={"is_active": update_data['is_active'], "action": "enabled" if update_data['is_active'] else "disabled"}
        )
        
        # Invalidate all sessions if user is disabled
        if not update_data['is_active']:
            await db.user_sessions.delete_many({"user_id": user_id})
    
    updated_user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if isinstance(updated_user.get('created_at'), str):
        updated_user['created_at'] = datetime.fromisoformat(updated_user['created_at'])
    return updated_user

@api_router.patch("/users/{user_id}/status")
async def toggle_user_status(
    user_id: str,
    is_active: bool,
    current_user: User = Depends(require_role("admin"))
):
    """Enable or disable a user"""
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot disable your own account")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"is_active": is_active}}
    )
    
    # Log audit
    await log_audit(
        user=current_user,
        action="update",
        resource_type="user",
        resource_id=user_id,
        resource_name=user.get('name'),
        details={"is_active": is_active, "action": "enabled" if is_active else "disabled"}
    )
    
    # Invalidate all sessions if user is disabled
    if not is_active:
        await db.user_sessions.delete_many({"user_id": user_id})
    
    status = "enabled" if is_active else "disabled"
    return {"message": f"User '{user.get('name')}' has been {status}"}

@api_router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(require_role("admin"))
):
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    result = await db.users.delete_one({"user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete user sessions
    await db.user_sessions.delete_many({"user_id": user_id})
    return {"message": "User deleted successfully"}


# ========== PRODUCT ROUTES (Manager+) ==========

@api_router.post("/products", response_model=Product)
async def create_product(
    product: ProductCreate,
    current_user: User = Depends(require_role("manager")),
    session_token: Optional[str] = Cookie(None)
):
    if not product.product_name or not product.product_name.strip():
        raise HTTPException(status_code=422, detail="Product name cannot be empty")
    
    # Get current warehouse from session
    current_warehouse = await get_current_warehouse(session_token)
    
    # Check if product already exists in this warehouse
    existing = await db.products.find_one({
        "product_name": product.product_name,
        "warehouse": current_warehouse
    }, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Product with this name already exists in this warehouse")
    
    # Create product with current warehouse
    product_data = product.model_dump()
    product_data['warehouse'] = current_warehouse
    product_obj = Product(**product_data, created_by=current_user.user_id)
    doc = product_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.products.insert_one(doc)
    return product_obj

@api_router.get("/products", response_model=List[Product])
async def get_products(
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    # Get current warehouse from session
    current_warehouse = await get_current_warehouse(session_token)
    
    # Filter products by current warehouse
    products = await db.products.find({"warehouse": current_warehouse}, {"_id": 0}).to_list(1000)
    for product in products:
        if isinstance(product.get('created_at'), str):
            product['created_at'] = datetime.fromisoformat(product['created_at'])
    return products

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(
    product_id: str,
    product_update: ProductUpdate,
    current_user: User = Depends(require_role("manager"))
):
    existing = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = {k: v for k, v in product_update.model_dump().items() if v is not None}
    if update_data:
        await db.products.update_one({"id": product_id}, {"$set": update_data})
    
    updated = await db.products.find_one({"id": product_id}, {"_id": 0})
    if isinstance(updated.get('created_at'), str):
        updated['created_at'] = datetime.fromisoformat(updated['created_at'])
    return updated

@api_router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    current_user: User = Depends(require_role("manager"))
):
    transactions = await db.transactions.find_one({"product_id": product_id})
    if transactions:
        raise HTTPException(status_code=400, detail="Cannot delete product with existing transactions")
    
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Also delete opening stock for this product
    await db.opening_stock.delete_many({"product_id": product_id})
    return {"message": "Product deleted successfully"}


# ========== CATEGORY MASTER ROUTES ==========

@api_router.get("/categories")
async def get_categories(current_user: User = Depends(get_current_user)):
    """Get all active categories"""
    categories = await db.categories.find({"is_active": True}, {"_id": 0}).to_list(100)
    for cat in categories:
        if isinstance(cat.get('created_at'), str):
            cat['created_at'] = datetime.fromisoformat(cat['created_at'])
    return categories

@api_router.get("/categories/all")
async def get_all_categories(current_user: User = Depends(require_role("admin"))):
    """Get all categories including inactive (Admin only)"""
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    for cat in categories:
        if isinstance(cat.get('created_at'), str):
            cat['created_at'] = datetime.fromisoformat(cat['created_at'])
    return categories

@api_router.post("/categories", response_model=Category)
async def create_category(
    category: CategoryCreate,
    current_user: User = Depends(require_role("admin"))
):
    """Create a new category (Admin only)"""
    # Check if category already exists
    existing = await db.categories.find_one({"name": category.name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Category with this name already exists")
    
    category_obj = Category(
        name=category.name,
        description=category.description,
        created_by=current_user.user_id
    )
    doc = category_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.categories.insert_one(doc)
    return category_obj

@api_router.put("/categories/{category_id}")
async def update_category(
    category_id: str,
    category_update: CategoryUpdate,
    current_user: User = Depends(require_role("admin"))
):
    """Update a category (Admin only)"""
    existing = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Category not found")
    
    update_data = {k: v for k, v in category_update.model_dump().items() if v is not None}
    if update_data:
        await db.categories.update_one({"id": category_id}, {"$set": update_data})
    
    updated = await db.categories.find_one({"id": category_id}, {"_id": 0})
    return updated

@api_router.delete("/categories/{category_id}")
async def delete_category(
    category_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Delete a category (Admin only) - BLOCKED if products are mapped"""
    category = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Check if any products use this category - BLOCK deletion if mapped
    products_count = await db.products.count_documents({"category": category['name']})
    if products_count > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot delete category '{category['name']}'. {products_count} product(s) are mapped to this category. Please reassign products first."
        )
    
    # Log audit before deletion
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="category",
        resource_id=category_id,
        resource_name=category['name']
    )
    
    # Delete if no products are mapped
    await db.categories.delete_one({"id": category_id})
    return {"message": "Category deleted successfully"}


# ========== OPENING STOCK ROUTES ==========

@api_router.get("/opening-stock")
async def get_opening_stock(
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    """Get opening stock for all products in current warehouse"""
    current_warehouse = await get_current_warehouse(session_token)
    
    opening_stocks = await db.opening_stock.find(
        {"warehouse": current_warehouse}, 
        {"_id": 0}
    ).to_list(1000)
    
    return opening_stocks

@api_router.get("/opening-stock/all")
async def get_all_opening_stock(
    current_user: User = Depends(require_role("admin"))
):
    """Get opening stock for all products in all warehouses (Admin only)"""
    opening_stocks = await db.opening_stock.find({}, {"_id": 0}).to_list(1000)
    return opening_stocks

@api_router.post("/opening-stock")
async def set_opening_stock(
    opening_stock: OpeningStockCreate,
    current_user: User = Depends(require_role("manager"))
):
    """Set or update opening stock for a product in a warehouse"""
    # Check if product exists
    product = await db.products.find_one({"id": opening_stock.product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check if opening stock already exists for this product-warehouse combination
    existing = await db.opening_stock.find_one({
        "product_id": opening_stock.product_id,
        "warehouse": opening_stock.warehouse
    }, {"_id": 0})
    
    if existing:
        # Update existing
        await db.opening_stock.update_one(
            {"product_id": opening_stock.product_id, "warehouse": opening_stock.warehouse},
            {"$set": {
                "quantity": opening_stock.quantity,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        updated = await db.opening_stock.find_one({
            "product_id": opening_stock.product_id,
            "warehouse": opening_stock.warehouse
        }, {"_id": 0})
        return {"message": "Opening stock updated", "data": updated}
    else:
        # Create new
        stock_obj = OpeningStock(
            product_id=opening_stock.product_id,
            warehouse=opening_stock.warehouse,
            quantity=opening_stock.quantity,
            created_by=current_user.user_id
        )
        doc = stock_obj.model_dump()
        doc['as_of_date'] = doc['as_of_date'].isoformat()
        doc['updated_at'] = doc['updated_at'].isoformat()
        await db.opening_stock.insert_one(doc)
        doc.pop('_id', None)
        return {"message": "Opening stock created", "data": doc}

@api_router.put("/opening-stock/{product_id}/{warehouse}")
async def update_opening_stock(
    product_id: str,
    warehouse: str,
    stock_update: OpeningStockUpdate,
    current_user: User = Depends(require_role("manager"))
):
    """Update opening stock for a specific product in a warehouse"""
    result = await db.opening_stock.update_one(
        {"product_id": product_id, "warehouse": warehouse},
        {"$set": {
            "quantity": stock_update.quantity,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Opening stock not found")
    
    return {"message": "Opening stock updated successfully"}


# ========== VENDOR ROUTES (Manager+) ==========

@api_router.post("/vendors", response_model=Vendor)
async def create_vendor(
    vendor: VendorCreate,
    current_user: User = Depends(require_role("manager"))
):
    existing = await db.vendors.find_one({"vendor_name": vendor.vendor_name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Vendor with this name already exists")
    
    vendor_obj = Vendor(**vendor.model_dump(), created_by=current_user.user_id)
    doc = vendor_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.vendors.insert_one(doc)
    return vendor_obj

@api_router.get("/vendors", response_model=List[Vendor])
async def get_vendors(current_user: User = Depends(get_current_user)):
    vendors = await db.vendors.find({}, {"_id": 0}).to_list(1000)
    for vendor in vendors:
        if isinstance(vendor.get('created_at'), str):
            vendor['created_at'] = datetime.fromisoformat(vendor['created_at'])
    return vendors

@api_router.put("/vendors/{vendor_id}", response_model=Vendor)
async def update_vendor(
    vendor_id: str,
    vendor_update: VendorUpdate,
    current_user: User = Depends(require_role("manager"))
):
    existing = await db.vendors.find_one({"id": vendor_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    update_data = {k: v for k, v in vendor_update.model_dump().items() if v is not None}
    if update_data:
        await db.vendors.update_one({"id": vendor_id}, {"$set": update_data})
    
    updated = await db.vendors.find_one({"id": vendor_id}, {"_id": 0})
    if isinstance(updated.get('created_at'), str):
        updated['created_at'] = datetime.fromisoformat(updated['created_at'])
    return updated

@api_router.delete("/vendors/{vendor_id}")
async def delete_vendor(
    vendor_id: str,
    current_user: User = Depends(require_role("manager"))
):
    transactions = await db.transactions.find_one({"vendor_id": vendor_id})
    if transactions:
        raise HTTPException(status_code=400, detail="Cannot delete vendor with existing transactions")
    
    result = await db.vendors.delete_one({"id": vendor_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return {"message": "Vendor deleted successfully"}


# ========== TRANSACTION ROUTES (Manager+) ==========

@api_router.post("/transactions", response_model=Transaction)
async def create_transaction(
    transaction: TransactionCreate,
    current_user: User = Depends(require_role("manager")),
    session_token: Optional[str] = Cookie(None)
):
    # Get current warehouse from session
    current_warehouse = await get_current_warehouse(session_token)
    
    # Validate product exists
    product = await db.products.find_one({"id": transaction.product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Validate vendor exists
    vendor = await db.vendors.find_one({"id": transaction.vendor_id}, {"_id": 0})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    # Validate transaction type
    if transaction.transaction_type not in ['in', 'out']:
        raise HTTPException(status_code=400, detail="Transaction type must be 'in' or 'out'")
    
    # CHECK: Prevent negative stock for OUT transactions
    if transaction.transaction_type == 'out':
        # Calculate current stock using aggregation for better performance
        pipeline = [
            {"$match": {"product_id": transaction.product_id}},
            {"$group": {
                "_id": "$transaction_type",
                "total": {"$sum": "$quantity"}
            }}
        ]
        agg_result = await db.transactions.aggregate(pipeline).to_list(10)
        stock_totals = {r['_id']: r['total'] for r in agg_result}
        in_stock = stock_totals.get('in', 0)
        out_stock = stock_totals.get('out', 0)
        
        # Get opening stock
        opening = await db.opening_stock.find_one({
            "product_id": transaction.product_id,
            "warehouse": product.get('warehouse', 'Main Warehouse')
        }, {"_id": 0})
        opening_qty = opening.get('quantity', 0) if opening else 0
        
        current_stock = opening_qty + in_stock - out_stock
        
        if current_stock < transaction.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock. Current stock: {current_stock} kg, Requested: {transaction.quantity} kg"
            )
    
    # Create transaction with warehouse
    transaction_obj = Transaction(
        **transaction.model_dump(),
        product_name=product['product_name'],
        vendor_name=vendor['vendor_name'],
        created_by=current_user.user_id,
        warehouse=current_warehouse
    )
    
    doc = transaction_obj.model_dump()
    doc['transaction_date'] = doc['transaction_date'].isoformat()
    await db.transactions.insert_one(doc)
    
    # Log audit for transaction
    await log_audit(
        user=current_user,
        action="create",
        resource_type="transaction",
        resource_id=transaction_obj.id,
        resource_name=f"{product['product_name']} - {transaction.transaction_type.upper()} {transaction.quantity}kg",
        details={
            "transaction_type": transaction.transaction_type,
            "quantity": transaction.quantity,
            "product": product['product_name'],
            "vendor": vendor['vendor_name']
        },
        warehouse=current_warehouse
    )
    
    return transaction_obj

@api_router.get("/transactions", response_model=List[Transaction])
async def get_transactions(
    product_id: Optional[str] = Query(None),
    vendor_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("date", regex="^(date|product|vendor)$"),
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    # Get current warehouse from session
    current_warehouse = await get_current_warehouse(session_token)
    
    # Get warehouse product IDs
    warehouse_products = await db.products.find({"warehouse": current_warehouse}, {"_id": 0, "id": 1}).to_list(1000)
    warehouse_product_ids = [p['id'] for p in warehouse_products]
    
    # Build query - include BOTH:
    # 1. Transactions for products in this warehouse (by product_id)
    # 2. Transactions directly linked to this warehouse (by warehouse field)
    base_query = {
        "$or": [
            {"product_id": {"$in": warehouse_product_ids}},
            {"warehouse": current_warehouse}
        ]
    }
    
    # Add filters
    additional_filters = []
    if product_id:
        additional_filters.append({"product_id": product_id})
    if vendor_id:
        additional_filters.append({"vendor_id": vendor_id})
    if start_date:
        additional_filters.append({"transaction_date": {"$gte": start_date}})
    if end_date:
        additional_filters.append({"transaction_date": {"$lte": end_date}})
    
    # Combine queries
    if additional_filters:
        query = {"$and": [base_query] + additional_filters}
    else:
        query = base_query
    
    # Determine sort order
    sort_field = "transaction_date"
    sort_order = -1  # descending for date
    if sort_by == "product":
        sort_field = "product_name"
        sort_order = 1
    elif sort_by == "vendor":
        sort_field = "vendor_name"
        sort_order = 1
    
    # Query with pagination
    transactions = await db.transactions.find(query, {"_id": 0}).sort(sort_field, sort_order).skip(skip).limit(limit).to_list(limit)
    
    for transaction in transactions:
        if isinstance(transaction.get('transaction_date'), str):
            transaction['transaction_date'] = datetime.fromisoformat(transaction['transaction_date'])
        # Ensure warehouse field is set
        if not transaction.get('warehouse'):
            transaction['warehouse'] = current_warehouse
    
    return transactions

@api_router.delete("/transactions/{transaction_id}")
async def delete_transaction(
    transaction_id: str,
    current_user: User = Depends(require_role("admin"))
):
    result = await db.transactions.delete_one({"id": transaction_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Transaction deleted successfully"}


# ========== TRANSACTION EDIT ENDPOINT ==========

@api_router.put("/transactions/{transaction_id}")
async def update_transaction(
    transaction_id: str,
    update_data: TransactionUpdate,
    current_user: User = Depends(require_role("manager")),
    session_token: Optional[str] = Cookie(None)
):
    """Edit an existing transaction with full audit trail"""
    current_warehouse = await get_current_warehouse(session_token)
    
    # Find the existing transaction
    existing = await db.transactions.find_one({"id": transaction_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Store original values for audit trail
    original_values = {
        "product_id": existing.get("product_id"),
        "product_name": existing.get("product_name"),
        "vendor_id": existing.get("vendor_id"),
        "vendor_name": existing.get("vendor_name"),
        "transaction_type": existing.get("transaction_type"),
        "quantity": existing.get("quantity"),
        "rate": existing.get("rate", 0),
        "notes": existing.get("notes"),
        "driver_name": existing.get("driver_name"),
        "driver_contact": existing.get("driver_contact"),
        "vehicle_number": existing.get("vehicle_number"),
        "transaction_date": existing.get("transaction_date")
    }
    
    # Build update dict
    update_dict = {}
    new_values = {}
    
    if update_data.product_id and update_data.product_id != existing.get("product_id"):
        product = await db.products.find_one({"id": update_data.product_id}, {"_id": 0})
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        update_dict["product_id"] = update_data.product_id
        update_dict["product_name"] = product["product_name"]
        new_values["product_id"] = update_data.product_id
        new_values["product_name"] = product["product_name"]
    
    if update_data.vendor_id and update_data.vendor_id != existing.get("vendor_id"):
        vendor = await db.vendors.find_one({"id": update_data.vendor_id}, {"_id": 0})
        if not vendor:
            raise HTTPException(status_code=404, detail="Vendor not found")
        update_dict["vendor_id"] = update_data.vendor_id
        update_dict["vendor_name"] = vendor["vendor_name"]
        new_values["vendor_id"] = update_data.vendor_id
        new_values["vendor_name"] = vendor["vendor_name"]
    
    if update_data.transaction_type and update_data.transaction_type != existing.get("transaction_type"):
        update_dict["transaction_type"] = update_data.transaction_type
        new_values["transaction_type"] = update_data.transaction_type
    
    if update_data.quantity is not None and update_data.quantity != existing.get("quantity"):
        # Validate stock for OUT transactions
        if (update_data.transaction_type or existing.get("transaction_type")) == "out":
            product_id = update_data.product_id or existing.get("product_id")
            # Calculate available stock
            pipeline = [
                {"$match": {"product_id": product_id, "warehouse": current_warehouse, "id": {"$ne": transaction_id}}},
                {"$group": {
                    "_id": None,
                    "total_in": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "in"]}, "$quantity", 0]}},
                    "total_out": {"$sum": {"$cond": [{"$eq": ["$transaction_type", "out"]}, "$quantity", 0]}}
                }}
            ]
            agg_result = await db.transactions.aggregate(pipeline).to_list(1)
            
            # Add opening stock
            opening = await db.opening_stock.find_one({"product_id": product_id, "warehouse": current_warehouse}, {"_id": 0})
            opening_qty = opening.get("quantity", 0) if opening else 0
            
            if agg_result:
                available = opening_qty + agg_result[0].get("total_in", 0) - agg_result[0].get("total_out", 0)
            else:
                available = opening_qty
            
            if update_data.quantity > available:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Insufficient stock. Available: {available:.2f} kg, Requested: {update_data.quantity:.2f} kg"
                )
        
        update_dict["quantity"] = update_data.quantity
        new_values["quantity"] = update_data.quantity
    
    if update_data.rate is not None:
        update_dict["rate"] = update_data.rate
        update_dict["amount"] = (update_data.quantity or existing.get("quantity", 0)) * update_data.rate
        new_values["rate"] = update_data.rate
    
    if update_data.notes is not None:
        update_dict["notes"] = update_data.notes
        new_values["notes"] = update_data.notes
    
    if update_data.driver_name is not None:
        update_dict["driver_name"] = update_data.driver_name
        new_values["driver_name"] = update_data.driver_name
    
    if update_data.driver_contact is not None:
        update_dict["driver_contact"] = update_data.driver_contact
        new_values["driver_contact"] = update_data.driver_contact
    
    if update_data.vehicle_number is not None:
        update_dict["vehicle_number"] = update_data.vehicle_number
        new_values["vehicle_number"] = update_data.vehicle_number
    
    if update_data.transaction_date:
        update_dict["transaction_date"] = update_data.transaction_date
        new_values["transaction_date"] = update_data.transaction_date
    
    if not update_dict:
        raise HTTPException(status_code=400, detail="No changes provided")
    
    # Add edit tracking
    edit_entry = {
        "edited_by": current_user.user_id,
        "edited_by_name": current_user.name,
        "edit_date": datetime.now(timezone.utc).isoformat(),
        "original_values": {k: str(v) if isinstance(v, datetime) else v for k, v in original_values.items() if k in new_values},
        "new_values": {k: str(v) if isinstance(v, datetime) else v for k, v in new_values.items()}
    }
    
    # Get existing edit history
    edit_history = existing.get("edit_history", [])
    edit_history.append(edit_entry)
    
    update_dict["is_edited"] = True
    update_dict["edit_history"] = edit_history
    update_dict["last_edited_by"] = current_user.user_id
    update_dict["last_edited_at"] = datetime.now(timezone.utc).isoformat()
    
    # Update the transaction
    await db.transactions.update_one(
        {"id": transaction_id},
        {"$set": update_dict}
    )
    
    # Log the edit in audit logs
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()),
        "action": "transaction_edited",
        "entity_type": "transaction",
        "entity_id": transaction_id,
        "user_id": current_user.user_id,
        "user_name": current_user.name,
        "warehouse": current_warehouse,
        "details": {
            "original_values": edit_entry["original_values"],
            "new_values": edit_entry["new_values"]
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    # Return updated transaction
    updated = await db.transactions.find_one({"id": transaction_id}, {"_id": 0})
    return updated


@api_router.get("/transactions/{transaction_id}/history")
async def get_transaction_history(
    transaction_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get edit history for a transaction"""
    transaction = await db.transactions.find_one({"id": transaction_id}, {"_id": 0})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return {
        "transaction_id": transaction_id,
        "is_edited": transaction.get("is_edited", False),
        "edit_history": transaction.get("edit_history", []),
        "last_edited_by": transaction.get("last_edited_by"),
        "last_edited_at": transaction.get("last_edited_at")
    }


# ========== ARCHIVE ENDPOINTS ==========

@api_router.post("/archive/items")
async def archive_items(
    item_ids: List[str],
    item_type: str = Query(..., regex="^(product|vendor|category)$"),
    reason: Optional[str] = None,
    current_user: User = Depends(require_role("manager")),
    session_token: Optional[str] = Cookie(None)
):
    """Archive multiple items of the same type"""
    current_warehouse = await get_current_warehouse(session_token)
    
    # Validate item type and get collection
    collection_map = {
        "product": db.products,
        "vendor": db.vendors,
        "category": db.categories
    }
    collection = collection_map.get(item_type)
    if collection is None:
        raise HTTPException(status_code=400, detail="Invalid item type")
    
    archived_count = 0
    errors = []
    
    for item_id in item_ids:
        # Find the item
        item = await collection.find_one({"id": item_id}, {"_id": 0})
        if not item:
            errors.append(f"{item_type} with id {item_id} not found")
            continue
        
        # Check for dependencies before archiving
        if item_type == "product":
            trans_count = await db.transactions.count_documents({"product_id": item_id})
            if trans_count > 0:
                errors.append(f"Product '{item.get('product_name')}' has {trans_count} transactions - archiving anyway but preserving history")
        elif item_type == "vendor":
            trans_count = await db.transactions.count_documents({"vendor_id": item_id})
            if trans_count > 0:
                errors.append(f"Vendor '{item.get('vendor_name')}' has {trans_count} transactions - archiving anyway but preserving history")
        
        # Create archive entry
        archive_entry = {
            "id": str(uuid.uuid4()),
            "original_id": item_id,
            "item_type": item_type,
            "item_data": item,
            "archived_by": current_user.user_id,
            "archived_by_name": current_user.name,
            "archived_at": datetime.now(timezone.utc).isoformat(),
            "warehouse": current_warehouse,
            "reason": reason
        }
        
        # Insert into archive collection
        await db.archived_items.insert_one(archive_entry)
        
        # Delete from original collection
        await collection.delete_one({"id": item_id})
        
        archived_count += 1
        
        # Log the archive action
        await db.audit_logs.insert_one({
            "id": str(uuid.uuid4()),
            "action": f"{item_type}_archived",
            "entity_type": item_type,
            "entity_id": item_id,
            "user_id": current_user.user_id,
            "user_name": current_user.name,
            "warehouse": current_warehouse,
            "details": {"item_name": item.get("product_name") or item.get("vendor_name") or item.get("name")},
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    
    return {
        "message": f"Archived {archived_count} {item_type}(s)",
        "archived_count": archived_count,
        "errors": errors if errors else None
    }


@api_router.get("/archive/items")
async def get_archived_items(
    item_type: Optional[str] = Query(None, regex="^(product|vendor|category)$"),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    """Get list of archived items"""
    current_warehouse = await get_current_warehouse(session_token)
    
    query = {"warehouse": current_warehouse}
    
    if item_type:
        query["item_type"] = item_type
    
    if search:
        query["$or"] = [
            {"item_data.product_name": {"$regex": search, "$options": "i"}},
            {"item_data.vendor_name": {"$regex": search, "$options": "i"}},
            {"item_data.name": {"$regex": search, "$options": "i"}}
        ]
    
    items = await db.archived_items.find(query, {"_id": 0}).sort("archived_at", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.archived_items.count_documents(query)
    
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "skip": skip
    }


@api_router.post("/archive/restore/{archive_id}")
async def restore_archived_item(
    archive_id: str,
    current_user: User = Depends(require_role("manager"))
):
    """Restore an archived item back to its original collection"""
    # Find the archived item
    archived = await db.archived_items.find_one({"id": archive_id}, {"_id": 0})
    if not archived:
        raise HTTPException(status_code=404, detail="Archived item not found")
    
    item_type = archived["item_type"]
    item_data = archived["item_data"]
    
    # Get the appropriate collection
    collection_map = {
        "product": db.products,
        "vendor": db.vendors,
        "category": db.categories
    }
    collection = collection_map.get(item_type)
    
    # Check if item with same ID already exists (shouldn't happen but safety check)
    existing = await collection.find_one({"id": item_data["id"]})
    if existing:
        raise HTTPException(status_code=400, detail=f"{item_type} with this ID already exists")
    
    # Restore the item
    await collection.insert_one(item_data)
    # Remove MongoDB internal _id added by insert to avoid serialization issues
    item_data.pop("_id", None)
    
    # Delete from archive
    await db.archived_items.delete_one({"id": archive_id})
    
    # Log the restore action
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()),
        "action": f"{item_type}_restored",
        "entity_type": item_type,
        "entity_id": item_data["id"],
        "user_id": current_user.user_id,
        "user_name": current_user.name,
        "warehouse": archived.get("warehouse"),
        "details": {"item_name": item_data.get("product_name") or item_data.get("vendor_name") or item_data.get("name")},
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "message": f"{item_type} restored successfully",
        "item": item_data
    }


@api_router.delete("/archive/{archive_id}")
async def permanently_delete_archived(
    archive_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Permanently delete an archived item (Admin only)"""
    archived = await db.archived_items.find_one({"id": archive_id}, {"_id": 0})
    if not archived:
        raise HTTPException(status_code=404, detail="Archived item not found")
    
    # Delete permanently
    await db.archived_items.delete_one({"id": archive_id})
    
    # Log the permanent deletion
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()),
        "action": f"{archived['item_type']}_permanently_deleted",
        "entity_type": archived["item_type"],
        "entity_id": archived["original_id"],
        "user_id": current_user.user_id,
        "user_name": current_user.name,
        "warehouse": archived.get("warehouse"),
        "details": {
            "item_name": archived["item_data"].get("product_name") or archived["item_data"].get("vendor_name") or archived["item_data"].get("name"),
            "originally_archived_at": archived.get("archived_at")
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    return {"message": "Item permanently deleted"}


# ========== INVENTORY ROUTES ==========

@api_router.get("/warehouses")
async def get_warehouses(current_user: User = Depends(get_current_user)):
    """Get list of all warehouses from warehouse collection"""
    warehouses_list = await db.warehouses.find({}, {"_id": 0}).to_list(1000)
    return [w.get('warehouse_name', 'Main Warehouse') for w in warehouses_list] if warehouses_list else ['Main Warehouse']

@api_router.get("/inventory")
async def get_inventory(
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    # Get current warehouse from session
    current_warehouse = await get_current_warehouse(session_token)
    
    # Filter products by current warehouse
    products = await db.products.find({"warehouse": current_warehouse}, {"_id": 0}).to_list(1000)
    product_ids = [p['id'] for p in products]
    
    # Use aggregation pipeline for efficient inventory calculation
    pipeline = [
        {"$match": {"product_id": {"$in": product_ids}, "warehouse": current_warehouse}},
        {"$group": {
            "_id": {"product_id": "$product_id", "type": "$transaction_type"},
            "total": {"$sum": "$quantity"},
            "latest_date": {"$max": "$transaction_date"},
            "latest_vendor": {"$last": "$vendor_name"}
        }}
    ]
    
    transaction_aggregates = await db.transactions.aggregate(pipeline).to_list(None)
    
    # Build lookup maps from aggregation results
    in_stock_map = {}
    out_stock_map = {}
    latest_vendor_map = {}
    
    for agg in transaction_aggregates:
        product_id = agg['_id']['product_id']
        trans_type = agg['_id']['type']
        
        if trans_type == 'in':
            in_stock_map[product_id] = agg['total']
            if product_id not in latest_vendor_map or agg.get('latest_date', '') > latest_vendor_map.get(product_id, {}).get('date', ''):
                latest_vendor_map[product_id] = {'vendor': agg.get('latest_vendor', 'N/A'), 'date': agg.get('latest_date', '')}
        elif trans_type == 'out':
            out_stock_map[product_id] = agg['total']
            if product_id not in latest_vendor_map or agg.get('latest_date', '') > latest_vendor_map.get(product_id, {}).get('date', ''):
                latest_vendor_map[product_id] = {'vendor': agg.get('latest_vendor', 'N/A'), 'date': agg.get('latest_date', '')}
    
    # Get opening stock for current warehouse
    opening_stocks = await db.opening_stock.find({"warehouse": current_warehouse}, {"_id": 0}).to_list(1000)
    opening_stock_map = {os['product_id']: os['quantity'] for os in opening_stocks}
    
    inventory = []
    for product in products:
        product_id = product['id']
        
        # Get values from lookup maps
        opening_qty = opening_stock_map.get(product_id, 0.0)
        in_stock = in_stock_map.get(product_id, 0.0)
        out_stock = out_stock_map.get(product_id, 0.0)
        
        # Current stock = Opening Stock + In Stock - Out Stock
        current_stock = opening_qty + in_stock - out_stock
        
        latest_vendor = latest_vendor_map.get(product_id, {}).get('vendor', 'N/A')
        
        inventory.append({
            "id": product_id,
            "product_name": product['product_name'],
            "category": product['category'],
            "warehouse": product.get('warehouse', 'Main Warehouse'),
            "opening_stock": opening_qty,
            "in_stock": in_stock,
            "out_stock": out_stock,
            "current_stock": current_stock,
            "vendor": latest_vendor,
            "low_stock_threshold": 500.0  # Fixed threshold at 500 kg
        })
    
    return inventory


# ========== MANUFACTURING ROUTES ==========

@api_router.post("/manufacturing/batch")
async def create_manufacturing_batch(
    batch: ManufacturingBatchCreate,
    current_user: User = Depends(require_role("manager")),
    session_token: Optional[str] = Cookie(None)
):
    """Create a manufacturing batch - converts raw materials to finished goods"""
    current_warehouse = await get_current_warehouse(session_token)
    
    # Validate output product exists
    output_product = await db.products.find_one({"id": batch.output_product_id}, {"_id": 0})
    if not output_product:
        raise HTTPException(status_code=404, detail="Output product not found")
    
    # Validate and check stock for all input products
    input_details = []
    for input_item in batch.inputs:
        product = await db.products.find_one({"id": input_item['product_id']}, {"_id": 0})
        if not product:
            raise HTTPException(status_code=404, detail=f"Input product {input_item['product_id']} not found")
        
        # Calculate current stock for this input - MUST filter by warehouse
        pipeline = [
            {"$match": {"product_id": input_item['product_id'], "warehouse": current_warehouse}},
            {"$group": {"_id": "$transaction_type", "total": {"$sum": "$quantity"}}}
        ]
        agg_result = await db.transactions.aggregate(pipeline).to_list(10)
        stock_totals = {r['_id']: r['total'] for r in agg_result}
        
        opening = await db.opening_stock.find_one({
            "product_id": input_item['product_id'],
            "warehouse": current_warehouse
        }, {"_id": 0})
        opening_qty = opening.get('quantity', 0) if opening else 0
        
        current_stock = opening_qty + stock_totals.get('in', 0) - stock_totals.get('out', 0)
        
        if current_stock < input_item['quantity']:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for {product['product_name']}. Available: {current_stock} kg, Required: {input_item['quantity']} kg"
            )
        
        input_details.append(ManufacturingInput(
            product_id=input_item['product_id'],
            product_name=product['product_name'],
            quantity=input_item['quantity']
        ))
    
    # Generate batch number
    batch_count = await db.manufacturing_batches.count_documents({})
    batch_number = f"MFG-{current_warehouse[:3].upper()}-{str(batch_count + 1).zfill(5)}"
    
    # Create manufacturing batch record
    batch_obj = ManufacturingBatch(
        batch_number=batch_number,
        warehouse=current_warehouse,
        inputs=[i.model_dump() for i in input_details],
        output_product_id=batch.output_product_id,
        output_product_name=output_product['product_name'],
        output_quantity=batch.output_quantity,
        process_loss=batch.process_loss,
        process_loss_notes=batch.process_loss_notes,
        created_by=current_user.user_id
    )
    
    doc = batch_obj.model_dump()
    doc['batch_date'] = doc['batch_date'].isoformat()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.manufacturing_batches.insert_one(doc)
    
    # Remove MongoDB _id from response
    doc.pop('_id', None)
    
    # Create OUT transactions for all input materials (deduct from inventory)
    for input_item in input_details:
        trans_doc = {
            "id": str(uuid.uuid4()),
            "product_id": input_item.product_id,
            "product_name": input_item.product_name,
            "vendor_id": "manufacturing",
            "vendor_name": f"Manufacturing - {batch_number}",
            "transaction_type": "out",
            "quantity": input_item.quantity,
            "transaction_date": datetime.now(timezone.utc).isoformat(),
            "notes": f"Manufacturing batch {batch_number} - Input",
            "driver_name": "N/A - Internal",
            "driver_contact": "N/A",
            "vehicle_number": "N/A",
            "created_by": current_user.user_id,
            "warehouse": current_warehouse,
            "manufacturing_batch_id": batch_obj.id  # Link to manufacturing batch
        }
        await db.transactions.insert_one(trans_doc)
    
    # Create IN transaction for output product (add to inventory)
    output_trans_doc = {
        "id": str(uuid.uuid4()),
        "product_id": batch.output_product_id,
        "product_name": output_product['product_name'],
        "vendor_id": "manufacturing",
        "vendor_name": f"Manufacturing - {batch_number}",
        "transaction_type": "in",
        "quantity": batch.output_quantity,
        "transaction_date": datetime.now(timezone.utc).isoformat(),
        "notes": f"Manufacturing batch {batch_number} - Output" + (f" (Process loss: {batch.process_loss} kg)" if batch.process_loss > 0 else ""),
        "driver_name": "N/A - Internal",
        "driver_contact": "N/A",
        "vehicle_number": "N/A",
        "created_by": current_user.user_id,
        "warehouse": current_warehouse,
        "manufacturing_batch_id": batch_obj.id  # Link to manufacturing batch
    }
    await db.transactions.insert_one(output_trans_doc)
    
    # Log audit
    await log_audit(
        user=current_user,
        action="create",
        resource_type="manufacturing_batch",
        resource_id=batch_obj.id,
        resource_name=batch_number,
        details={"inputs": len(input_details), "output": batch.output_quantity, "process_loss": batch.process_loss},
        warehouse=current_warehouse
    )
    
    return {
        "message": "Manufacturing batch created successfully",
        "batch": doc,
        "inputs_deducted": len(input_details),
        "output_added": batch.output_quantity
    }

@api_router.get("/manufacturing/batches")
async def get_manufacturing_batches(
    current_user: User = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    """Get all manufacturing batches for current warehouse"""
    current_warehouse = await get_current_warehouse(session_token)
    batches = await db.manufacturing_batches.find(
        {"warehouse": current_warehouse}, 
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return batches

@api_router.get("/manufacturing/batch/{batch_id}")
async def get_manufacturing_batch(
    batch_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get details of a specific manufacturing batch"""
    batch = await db.manufacturing_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Manufacturing batch not found")
    return batch


# ========== GOOGLE SHEETS OAUTH ==========

@api_router.get("/oauth/sheets/login")
async def sheets_login(current_user: User = Depends(require_role("admin"))):
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")
    
    flow = Flow.from_client_config({
        "web": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token"
        }
    }, scopes=SCOPES, redirect_uri=REDIRECT_URI)

    url, state = flow.authorization_url(
        access_type='offline',
        prompt='consent'
    )

    # Save state with user_id
    await db.oauth_states.insert_one({
        "state": state,
        "user_id": current_user.user_id,
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    })
    
    return {"auth_url": url}

@api_router.get("/oauth/sheets/callback")
async def sheets_callback(code: str, state: str):
    # Verify state
    state_doc = await db.oauth_states.find_one({"state": state}, {"_id": 0})
    if not state_doc:
        raise HTTPException(status_code=400, detail="Invalid state")
    
    user_id = state_doc["user_id"]
    await db.oauth_states.delete_one({"state": state})
    
    flow = Flow.from_client_config({
        "web": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token"
        }
    }, scopes=SCOPES, redirect_uri=REDIRECT_URI)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        flow.fetch_token(code=code)

    creds = flow.credentials
    
    # Save tokens
    token_doc = {
        "user_id": user_id,
        "access_token": creds.token,
        "refresh_token": creds.refresh_token,
        "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=3600)).isoformat(),
        "token_uri": creds.token_uri,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET
    }
    await db.google_sheets_tokens.update_one(
        {"user_id": user_id},
        {"$set": token_doc},
        upsert=True
    )
    
    return RedirectResponse("/dashboard")

async def get_sheets_creds(user_id: str):
    token = await db.google_sheets_tokens.find_one({"user_id": user_id}, {"_id": 0})
    if not token:
        raise HTTPException(status_code=404, detail="Google Sheets not connected")
    
    creds = Credentials(
        token=token["access_token"],
        refresh_token=token.get("refresh_token"),
        token_uri=token["token_uri"],
        client_id=token["client_id"],
        client_secret=token["client_secret"]
    )

    expires = datetime.fromisoformat(token["expires_at"])
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) >= expires:
        creds.refresh(GoogleRequest())
        await db.google_sheets_tokens.update_one(
            {"user_id": user_id},
            {"$set": {
                "access_token": creds.token,
                "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=3600)).isoformat()
            }}
        )

    return creds


# ========== BACKUP ROUTES ==========

@api_router.post("/backup/manual")
async def manual_backup(current_user: User = Depends(require_role("admin"))):
    try:
        # Get Google Sheets credentials
        creds = await get_sheets_creds(current_user.user_id)
        service = build('sheets', 'v4', credentials=creds)
        
        # Get backup config
        config = await db.backup_configs.find_one({"user_id": current_user.user_id}, {"_id": 0})
        
        # Get inventory data
        inventory = await get_inventory(current_user)
        
        # Prepare data for sheets
        headers = ["Product Name", "Category", "Vendor", "In Stock (kg)", "Out Stock (kg)", "Current Stock (kg)", "Threshold (kg)", "Date"]
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        
        rows = [[
            item['product_name'],
            item['category'],
            item['vendor'],
            item['in_stock'],
            item['out_stock'],
            item['current_stock'],
            item['threshold'],
            date_str
        ] for item in inventory]
        
        values = [headers] + rows
        
        # Create or update spreadsheet
        spreadsheet_id = config.get('spreadsheet_id') if config else None
        
        if not spreadsheet_id:
            # Create new spreadsheet
            spreadsheet = {
                'properties': {'title': 'Inventory Backup'},
                'sheets': [{'properties': {'title': 'Current Stock'}}]
            }
            spreadsheet = service.spreadsheets().create(body=spreadsheet).execute()
            spreadsheet_id = spreadsheet['spreadsheetId']
            
            # Update config
            await db.backup_configs.update_one(
                {"user_id": current_user.user_id},
                {"$set": {"spreadsheet_id": spreadsheet_id}},
                upsert=True
            )
        
        # Write data
        range_name = 'Current Stock!A1'
        body = {"values": values}
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption="RAW",
            body=body
        ).execute()
        
        # Update last backup time
        await db.backup_configs.update_one(
            {"user_id": current_user.user_id},
            {"$set": {"last_backup_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True
        )
        
        return {
            "message": "Backup completed successfully",
            "spreadsheet_id": spreadsheet_id,
            "spreadsheet_url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"
        }
    except Exception as e:
        logging.error(f"Backup failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

@api_router.get("/backup/config")
async def get_backup_config(current_user: User = Depends(require_role("admin"))):
    config = await db.backup_configs.find_one({"user_id": current_user.user_id}, {"_id": 0})
    if not config:
        return {
            "user_id": current_user.user_id,
            "auto_backup_enabled": False,
            "backup_interval_hours": 12,
            "spreadsheet_id": None,
            "last_backup_at": None
        }
    
    if isinstance(config.get('last_backup_at'), str):
        config['last_backup_at'] = datetime.fromisoformat(config['last_backup_at'])
    
    return config

@api_router.put("/backup/config")
async def update_backup_config(
    config_update: BackupConfigUpdate,
    current_user: User = Depends(require_role("admin"))
):
    update_data = {k: v for k, v in config_update.model_dump().items() if v is not None}
    
    if update_data:
        await db.backup_configs.update_one(
            {"user_id": current_user.user_id},
            {"$set": update_data},
            upsert=True
        )
        
        # Reschedule backup if interval changed
        if 'backup_interval_hours' in update_data or 'auto_backup_enabled' in update_data:
            await schedule_auto_backup(current_user.user_id)
    
    return await get_backup_config(current_user)

async def schedule_auto_backup(user_id: str):
    config = await db.backup_configs.find_one({"user_id": user_id}, {"_id": 0})
    if not config or not config.get('auto_backup_enabled'):
        return
    
    interval_hours = config.get('backup_interval_hours', 12)
    
    # Remove existing job if any
    job_id = f"backup_{user_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    
    # Add new job
    scheduler.add_job(
        perform_auto_backup,
        'interval',
        hours=interval_hours,
        args=[user_id],
        id=job_id
    )

async def perform_auto_backup(user_id: str):
    try:
        user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
        if not user:
            return
        
        user_obj = User(**user)
        await manual_backup(user_obj)
        logging.info(f"Auto backup completed for user {user_id}")
    except Exception as e:
        logging.error(f"Auto backup failed for user {user_id}: {str(e)}")


# ========== CHALLAN ROUTES ==========

def generate_challan_number():
    """Generate unique challan number in format CH-YYYYMMDD-XXXX"""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_part = ''.join(random.choices(string.digits, k=4))
    return f"CH-{date_part}-{random_part}"

@api_router.post("/challans/save")
async def save_challan(
    challan_data: ChallanCreate,
    current_user: User = Depends(require_role("manager")),
    current_warehouse: str = Depends(get_current_warehouse)
):
    """Save a challan to the database"""
    # Check for duplicate save based on transaction_ids
    if challan_data.transaction_ids:
        existing = await db.challans.find_one({
            "transaction_ids": {"$all": challan_data.transaction_ids},
            "status": "saved"
        }, {"_id": 0})
        if existing:
            raise HTTPException(
                status_code=400, 
                detail=f"Challan already saved for these transactions. Challan Number: {existing['challan_number']}"
            )
    
    # Build items list with full details including rate and amount
    items = []
    total_qty = 0
    total_amt = 0
    for item in challan_data.items:
        qty = item.get("quantity", 0)
        rate = item.get("rate", 0)
        amount = item.get("amount", qty * rate)
        items.append({
            "product_id": item.get("product_id", ""),
            "product_name": item.get("product_name", ""),
            "category": item.get("category", ""),
            "quantity": qty,
            "unit": item.get("unit", "kg"),
            "rate": rate,
            "amount": amount,
            "sku": item.get("sku", ""),
            "transaction_id": item.get("transaction_id", "")
        })
        total_qty += qty
        total_amt += amount
    
    # Create challan
    challan = {
        "id": str(uuid.uuid4()),
        "challan_number": generate_challan_number(),
        "from_warehouse": challan_data.from_warehouse,
        "from_location": challan_data.from_location,
        "to_name": challan_data.to_name,
        "to_address": challan_data.to_address,
        "to_phone": challan_data.to_phone,
        "to_gst": challan_data.to_gst,
        "vehicle_number": challan_data.vehicle_number,
        "driver_name": challan_data.driver_name,
        "driver_phone": challan_data.driver_phone,
        "items": items,
        "total_quantity": total_qty,
        "total_amount": total_amt,
        "challan_date": datetime.now(timezone.utc).isoformat(),
        "transaction_ids": challan_data.transaction_ids,
        "page_size": challan_data.page_size,
        "status": "saved",
        "notes": challan_data.notes,
        "created_by": current_user.user_id,
        "warehouse": current_warehouse,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.challans.insert_one(challan)
    
    # Log audit
    await log_audit(
        user=current_user,
        action="create",
        resource_type="challan",
        resource_id=challan["id"],
        resource_name=challan["challan_number"],
        details={"to_name": challan_data.to_name, "total_quantity": total_qty},
        warehouse=current_warehouse
    )
    
    return {
        "message": "Challan saved successfully",
        "challan_id": challan["id"],
        "challan_number": challan["challan_number"]
    }

@api_router.get("/challans")
async def get_challans(
    current_user: User = Depends(get_current_user),
    current_warehouse: str = Depends(get_current_warehouse),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    party_name: Optional[str] = None,
    challan_number: Optional[str] = None,
    transaction_id: Optional[str] = None,
    page: int = 1,
    limit: int = 50
):
    """Get saved challans with filters"""
    query = {"warehouse": current_warehouse, "status": "saved"}
    
    if start_date:
        query["challan_date"] = query.get("challan_date", {})
        query["challan_date"]["$gte"] = start_date
    if end_date:
        query["challan_date"] = query.get("challan_date", {})
        query["challan_date"]["$lte"] = end_date
    if party_name:
        query["to_name"] = {"$regex": party_name, "$options": "i"}
    if challan_number:
        query["challan_number"] = {"$regex": challan_number, "$options": "i"}
    if transaction_id:
        query["transaction_ids"] = transaction_id
    
    skip = (page - 1) * limit
    total = await db.challans.count_documents(query)
    
    challans = await db.challans.find(query, {"_id": 0}).sort("challan_date", -1).skip(skip).limit(limit).to_list(limit)
    
    return {
        "challans": challans,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit
    }

@api_router.get("/challans/check-saved")
async def check_challan_saved(
    transaction_ids: str = Query(..., description="Comma-separated transaction IDs"),
    current_user: User = Depends(get_current_user)
):
    """Check if a challan already exists for given transaction IDs"""
    trans_ids = [tid.strip() for tid in transaction_ids.split(",") if tid.strip()]
    if not trans_ids:
        return {"saved": False}
    
    existing = await db.challans.find_one({
        "transaction_ids": {"$all": trans_ids},
        "status": "saved"
    }, {"_id": 0, "id": 1, "challan_number": 1})
    
    if existing:
        return {"saved": True, "challan_id": existing["id"], "challan_number": existing["challan_number"]}
    return {"saved": False}

@api_router.get("/challans/{challan_id}")
async def get_challan_by_id(
    challan_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get a specific challan by ID"""
    challan = await db.challans.find_one({"id": challan_id}, {"_id": 0})
    if not challan:
        raise HTTPException(status_code=404, detail="Challan not found")
    return challan

@api_router.delete("/challans/{challan_id}")
async def delete_challan(
    challan_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Delete a saved challan (Admin only)"""
    challan = await db.challans.find_one({"id": challan_id}, {"_id": 0})
    if not challan:
        raise HTTPException(status_code=404, detail="Challan not found")
    
    await db.challans.delete_one({"id": challan_id})
    
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="challan",
        resource_id=challan_id,
        resource_name=challan["challan_number"]
    )
    
    return {"message": "Challan deleted successfully"}


# ========== AUDIT LOG ROUTES (Admin Only) ==========

@api_router.get("/admin/audit-logs")
async def get_audit_logs(
    current_user: User = Depends(require_role("admin")),
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50
):
    """Get audit logs with optional filters"""
    query = {}
    
    if user_id:
        query["user_id"] = user_id
    if action:
        query["action"] = action
    if resource_type:
        query["resource_type"] = resource_type
    
    if start_date:
        query["timestamp"] = query.get("timestamp", {})
        query["timestamp"]["$gte"] = start_date
    if end_date:
        query["timestamp"] = query.get("timestamp", {})
        query["timestamp"]["$lte"] = end_date
    
    skip = (page - 1) * limit
    
    # Get total count
    total = await db.audit_logs.count_documents(query)
    
    # Get logs sorted by timestamp (newest first)
    logs = await db.audit_logs.find(query, {"_id": 0}).sort("timestamp", -1).skip(skip).limit(limit).to_list(limit)
    
    return {
        "logs": logs,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit
    }

@api_router.get("/admin/audit-logs/users")
async def get_audit_log_users(current_user: User = Depends(require_role("admin"))):
    """Get unique users from audit logs for filtering"""
    users = await db.audit_logs.distinct("user_name")
    return users

@api_router.delete("/admin/audit-logs/cleanup")
async def cleanup_audit_logs(current_user: User = Depends(require_role("admin"))):
    """Delete audit logs older than 30 days"""
    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    result = await db.audit_logs.delete_many({"timestamp": {"$lt": cutoff_date}})
    
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="audit_logs",
        details={"deleted_count": result.deleted_count, "cutoff_date": cutoff_date}
    )
    
    return {"message": f"Deleted {result.deleted_count} audit logs older than 30 days"}


# ========== LOCAL BACKUP & RESTORE ROUTES (Admin Only) ==========

@api_router.post("/admin/local-backup")
async def create_local_backup(current_user: User = Depends(require_role("admin")), notes: Optional[str] = None):
    """Create a local MongoDB backup (JSON export)"""
    try:
        timestamp = datetime.now(timezone.utc)
        filename = f"backup_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        file_path = BACKUPS_DIR / filename
        
        # Collections to backup
        collections = ["users", "products", "vendors", "transactions", "warehouses", 
                      "categories", "manufacturing_batches", "opening_stocks", "user_warehouses"]
        
        backup_data = {
            "metadata": {
                "created_at": timestamp.isoformat(),
                "created_by": current_user.user_id,
                "created_by_name": current_user.name,
                "version": "1.0"
            },
            "collections": {}
        }
        
        record_counts = {}
        
        for coll_name in collections:
            docs = await db[coll_name].find({}, {"_id": 0}).to_list(None)
            backup_data["collections"][coll_name] = docs
            record_counts[coll_name] = len(docs)
        
        # Write to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        file_size = file_path.stat().st_size
        
        # Store backup record in DB
        backup_record = {
            "id": str(uuid.uuid4()),
            "filename": filename,
            "file_path": str(file_path),
            "file_size": file_size,
            "backup_type": "manual",
            "collections_backed_up": collections,
            "record_counts": record_counts,
            "created_by": current_user.user_id,
            "created_at": timestamp.isoformat(),
            "notes": notes
        }
        await db.local_backups.insert_one(backup_record)
        
        # Log audit
        await log_audit(
            user=current_user,
            action="create",
            resource_type="backup",
            resource_id=backup_record["id"],
            resource_name=filename,
            details={"file_size": file_size, "record_counts": record_counts}
        )
        
        return {
            "message": "Backup created successfully",
            "backup_id": backup_record["id"],
            "filename": filename,
            "file_size": file_size,
            "record_counts": record_counts
        }
    except Exception as e:
        logging.error(f"Backup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

@api_router.get("/admin/local-backups")
async def list_local_backups(current_user: User = Depends(require_role("admin"))):
    """List all local backups"""
    backups = await db.local_backups.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    # Check if files still exist
    for backup in backups:
        backup["file_exists"] = Path(backup.get("file_path", "")).exists()
    
    return backups

@api_router.post("/admin/local-restore/{backup_id}")
async def restore_local_backup(
    backup_id: str,
    current_user: User = Depends(require_role("admin")),
    confirm: bool = False
):
    """Restore from a local backup"""
    if not confirm:
        raise HTTPException(status_code=400, detail="Please confirm restore by setting confirm=true")
    
    # Find backup record
    backup = await db.local_backups.find_one({"id": backup_id}, {"_id": 0})
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")
    
    file_path = Path(backup["file_path"])
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found on disk")
    
    try:
        # Read backup file
        with open(file_path, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        restored_counts = {}
        
        # Restore each collection
        for coll_name, docs in backup_data.get("collections", {}).items():
            if docs:
                # Clear existing data
                await db[coll_name].delete_many({})
                # Insert backup data
                await db[coll_name].insert_many(docs)
                restored_counts[coll_name] = len(docs)
        
        # Log audit
        await log_audit(
            user=current_user,
            action="restore",
            resource_type="backup",
            resource_id=backup_id,
            resource_name=backup["filename"],
            details={"restored_counts": restored_counts, "backup_date": backup.get("created_at")}
        )
        
        return {
            "message": "Restore completed successfully",
            "backup_id": backup_id,
            "backup_date": backup.get("created_at"),
            "restored_counts": restored_counts
        }
    except Exception as e:
        logging.error(f"Restore failed: {e}")
        raise HTTPException(status_code=500, detail=f"Restore failed: {str(e)}")

@api_router.delete("/admin/local-backup/{backup_id}")
async def delete_local_backup(backup_id: str, current_user: User = Depends(require_role("admin"))):
    """Delete a local backup"""
    backup = await db.local_backups.find_one({"id": backup_id}, {"_id": 0})
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")
    
    # Delete file if exists
    file_path = Path(backup.get("file_path", ""))
    if file_path.exists():
        file_path.unlink()
    
    # Delete record
    await db.local_backups.delete_one({"id": backup_id})
    
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="backup",
        resource_id=backup_id,
        resource_name=backup.get("filename")
    )
    
    return {"message": "Backup deleted successfully"}

@api_router.get("/admin/local-backup/{backup_id}/download")
async def download_local_backup(
    backup_id: str,
    current_user: User = Depends(require_role("admin"))
):
    """Download a backup file"""
    
    backup = await db.local_backups.find_one({"id": backup_id}, {"_id": 0})
    if not backup:
        raise HTTPException(status_code=404, detail="Backup not found")
    
    file_path = Path(backup.get("file_path", ""))
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found on disk")
    
    # Log audit
    await log_audit(
        user=current_user,
        action="download",
        resource_type="backup",
        resource_id=backup_id,
        resource_name=backup.get("filename")
    )
    
    return FileResponse(
        path=str(file_path),
        filename=backup.get("filename"),
        media_type="application/json"
    )

# ========== FULL DATABASE BACKUP (ADMIN ONLY) ==========

@api_router.get("/admin/full-backup")
async def download_full_database_backup(
    current_user: User = Depends(require_role("admin"))
):
    """
    Download a complete backup of ALL collections in the database.
    Returns a ZIP file containing one JSON file per collection plus a manifest.
    Uses MongoDB Extended JSON (Canonical) to preserve all BSON types.
    """
    try:
        # Get IST timezone for filename
        ist = pytz.timezone('Asia/Kolkata')
        now_utc = datetime.now(timezone.utc)
        now_ist = now_utc.astimezone(ist)
        
        # Generate filename with IST timestamp
        filename = f"sps_full_backup_{now_ist.strftime('%Y%m%d_%H%M%S')}.zip"
        
        # Get all collection names dynamically
        collection_names = await db.list_collection_names()
        
        # Create ZIP in memory
        zip_buffer = io.BytesIO()
        
        manifest = {
            "database_name": os.environ.get('DB_NAME', 'unknown'),
            "export_time_utc": now_utc.isoformat(),
            "export_time_ist": now_ist.isoformat(),
            "exported_by": current_user.name,
            "exported_by_email": current_user.email,
            "collections": {},
            "total_documents": 0
        }
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for coll_name in sorted(collection_names):
                # Get all documents including _id
                docs = await db[coll_name].find({}).to_list(None)
                
                # Serialize using CANONICAL_JSON_OPTIONS to preserve BSON types
                json_data = json_util.dumps(docs, json_options=CANONICAL_JSON_OPTIONS, indent=2)
                
                # Add to ZIP
                zip_file.writestr(f"{coll_name}.json", json_data)
                
                # Update manifest
                manifest["collections"][coll_name] = len(docs)
                manifest["total_documents"] += len(docs)
            
            # Add manifest
            manifest_json = json.dumps(manifest, indent=2)
            zip_file.writestr("manifest.json", manifest_json)
        
        # Reset buffer position
        zip_buffer.seek(0)
        
        # Log audit entry
        await log_audit(
            user=current_user,
            action="full_backup_downloaded",
            resource_type="database",
            resource_id=filename,
            resource_name=f"Full database backup ({manifest['total_documents']} documents)"
        )
        
        logging.info(f"Full database backup downloaded by {current_user.email}: {filename}")
        
        # Stream the ZIP file
        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
        
    except Exception as e:
        logging.error(f"Full backup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

# ========== SCHEDULED BACKUP JOB ==========

async def scheduled_local_backup():
    """Automated daily backup at 7:00 AM server time"""
    try:
        logging.info("Starting scheduled daily backup...")
        timestamp = datetime.now(timezone.utc)
        filename = f"backup_auto_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        file_path = BACKUPS_DIR / filename
        
        # Collections to backup
        collections = ["users", "products", "vendors", "transactions", "warehouses", 
                      "categories", "manufacturing_batches", "opening_stocks", "user_warehouses",
                      "audit_logs"]
        
        backup_data = {
            "metadata": {
                "created_at": timestamp.isoformat(),
                "created_by": "SYSTEM",
                "created_by_name": "Automated Backup",
                "version": "1.0",
                "backup_type": "scheduled"
            },
            "collections": {}
        }
        
        record_counts = {}
        total_records = 0
        
        for coll_name in collections:
            docs = await db[coll_name].find({}, {"_id": 0}).to_list(None)
            backup_data["collections"][coll_name] = docs
            record_counts[coll_name] = len(docs)
            total_records += len(docs)
        
        # Write to file
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        file_size = file_path.stat().st_size
        
        # Store backup record
        backup_record = {
            "id": str(uuid.uuid4()),
            "filename": filename,
            "file_path": str(file_path),
            "file_size": file_size,
            "backup_type": "scheduled",
            "status": "successful",
            "collections_backed_up": collections,
            "record_counts": record_counts,
            "created_by": "SYSTEM",
            "created_at": timestamp.isoformat(),
            "notes": f"Automated daily backup - {total_records} total records"
        }
        await db.local_backups.insert_one(backup_record)
        
        logging.info(f"Scheduled backup completed: {filename} ({file_size} bytes, {total_records} records)")
        
        # Run retention cleanup - delete backups older than 30 days
        await cleanup_old_backups()
        
    except Exception as e:
        logging.error(f"Scheduled backup failed: {e}")
        # Record failed backup
        await db.local_backups.insert_one({
            "id": str(uuid.uuid4()),
            "filename": f"backup_auto_FAILED_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
            "backup_type": "scheduled",
            "status": "failed",
            "error_message": str(e),
            "created_by": "SYSTEM",
            "created_at": datetime.now(timezone.utc).isoformat()
        })

async def cleanup_old_backups():
    """Delete backups older than 30 days"""
    try:
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
        cutoff_str = cutoff_date.isoformat()
        
        # Find old backups
        old_backups = await db.local_backups.find({
            "created_at": {"$lt": cutoff_str},
            "backup_type": "scheduled"  # Only auto-delete scheduled backups
        }, {"_id": 0}).to_list(100)
        
        deleted_count = 0
        for backup in old_backups:
            # Delete file
            file_path = Path(backup.get("file_path", ""))
            if file_path.exists():
                file_path.unlink()
            # Delete record
            await db.local_backups.delete_one({"id": backup["id"]})
            deleted_count += 1
        
        if deleted_count > 0:
            logging.info(f"Retention cleanup: Deleted {deleted_count} backups older than 30 days")
    except Exception as e:
        logging.error(f"Backup retention cleanup failed: {e}")

# Schedule daily backup at 7:00 AM
scheduler.add_job(
    scheduled_local_backup,
    'cron',
    hour=7,
    minute=0,
    id='daily_local_backup'
)


# ========== MANUFACTURING EDIT ENDPOINT ==========

@api_router.put("/manufacturing/batch/{batch_id}")
async def update_manufacturing_batch(
    batch_id: str,
    update_data: ManufacturingBatchUpdate,
    current_user: User = Depends(require_role("manager")),
    current_warehouse: str = Depends(get_current_warehouse)
):
    """Edit a manufacturing batch and recalculate inventory"""
    # Find existing batch
    existing = await db.manufacturing_batches.find_one({"id": batch_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Manufacturing batch not found")
    
    batch_number = existing['batch_number']
    
    # STEP 1: Delete ALL old transactions linked to this batch
    # Use manufacturing_batch_id for reliable deletion (fallback to notes for legacy data)
    delete_result = await db.transactions.delete_many({
        "$or": [
            {"manufacturing_batch_id": batch_id},
            {"notes": {"$regex": f"^Manufacturing batch {batch_number}"}}
        ]
    })
    logging.info(f"Deleted {delete_result.deleted_count} old transactions for batch {batch_number}")
    
    # STEP 2: Prepare update data
    update_dict = {}
    
    # Process new inputs if provided
    new_inputs = []
    if update_data.inputs:
        for inp in update_data.inputs:
            product = await db.products.find_one({"id": inp["product_id"]}, {"_id": 0})
            if not product:
                raise HTTPException(status_code=404, detail=f"Input product {inp['product_id']} not found")
            
            # Validate stock availability for this input (AFTER old transactions deleted)
            pipeline = [
                {"$match": {"product_id": inp["product_id"], "warehouse": current_warehouse}},
                {"$group": {"_id": "$transaction_type", "total": {"$sum": "$quantity"}}}
            ]
            agg_result = await db.transactions.aggregate(pipeline).to_list(10)
            stock_totals = {r['_id']: r['total'] for r in agg_result}
            
            opening = await db.opening_stock.find_one({
                "product_id": inp["product_id"],
                "warehouse": current_warehouse
            }, {"_id": 0})
            opening_qty = opening.get('quantity', 0) if opening else 0
            
            current_stock = opening_qty + stock_totals.get('in', 0) - stock_totals.get('out', 0)
            
            if current_stock < inp['quantity']:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product['product_name']}. Available: {current_stock:.2f} kg, Required: {inp['quantity']:.2f} kg"
                )
            
            new_inputs.append({
                "product_id": inp["product_id"],
                "product_name": product["product_name"],
                "quantity": inp["quantity"]
            })
        update_dict["inputs"] = new_inputs
    else:
        # Use existing inputs
        new_inputs = existing.get("inputs", [])
    
    # Get output product details
    output_product_id = update_data.output_product_id or existing["output_product_id"]
    output_quantity = update_data.output_quantity if update_data.output_quantity is not None else existing["output_quantity"]
    process_loss = update_data.process_loss if update_data.process_loss is not None else existing.get("process_loss", 0)
    process_loss_notes = update_data.process_loss_notes if update_data.process_loss_notes is not None else existing.get("process_loss_notes", "")
    
    output_product = await db.products.find_one({"id": output_product_id}, {"_id": 0})
    if not output_product:
        raise HTTPException(status_code=404, detail="Output product not found")
    
    # Update fields
    if update_data.output_product_id:
        update_dict["output_product_id"] = update_data.output_product_id
        update_dict["output_product_name"] = output_product["product_name"]
    if update_data.output_quantity is not None:
        update_dict["output_quantity"] = update_data.output_quantity
    if update_data.process_loss is not None:
        update_dict["process_loss"] = update_data.process_loss
    if update_data.process_loss_notes is not None:
        update_dict["process_loss_notes"] = update_data.process_loss_notes
    
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    update_dict["updated_by"] = current_user.user_id
    
    # STEP 3: Update batch record in DB
    await db.manufacturing_batches.update_one({"id": batch_id}, {"$set": update_dict})
    
    # STEP 4: Create NEW transactions for the updated batch
    # Create OUT transactions for inputs (deduct from inventory)
    for inp in new_inputs:
        trans_doc = {
            "id": str(uuid.uuid4()),
            "product_id": inp["product_id"],
            "product_name": inp["product_name"],
            "vendor_id": "manufacturing",
            "vendor_name": f"Manufacturing - {batch_number}",
            "transaction_type": "out",
            "quantity": inp["quantity"],
            "transaction_date": datetime.now(timezone.utc).isoformat(),
            "notes": f"Manufacturing batch {batch_number} - Input",
            "driver_name": "N/A - Internal",
            "driver_contact": "N/A",
            "vehicle_number": "N/A",
            "created_by": current_user.user_id,
            "warehouse": current_warehouse,
            "manufacturing_batch_id": batch_id
        }
        await db.transactions.insert_one(trans_doc)
    
    # Create IN transaction for output (add to inventory)
    output_trans = {
        "id": str(uuid.uuid4()),
        "product_id": output_product_id,
        "product_name": output_product["product_name"],
        "vendor_id": "manufacturing",
        "vendor_name": f"Manufacturing - {batch_number}",
        "transaction_type": "in",
        "quantity": output_quantity,
        "transaction_date": datetime.now(timezone.utc).isoformat(),
        "notes": f"Manufacturing batch {batch_number} - Output" + (f" (Process loss: {process_loss} kg)" if process_loss > 0 else ""),
        "driver_name": "N/A - Internal",
        "driver_contact": "N/A",
        "vehicle_number": "N/A",
        "created_by": current_user.user_id,
        "warehouse": current_warehouse,
        "manufacturing_batch_id": batch_id
    }
    await db.transactions.insert_one(output_trans)
    
    # STEP 5: Log audit
    await log_audit(
        user=current_user,
        action="update",
        resource_type="manufacturing_batch",
        resource_id=batch_id,
        resource_name=batch_number,
        details={
            "inputs": len(new_inputs),
            "output_quantity": output_quantity,
            "process_loss": process_loss
        },
        warehouse=current_warehouse
    )
    
    return {
        "message": "Manufacturing batch updated successfully",
        "batch_id": batch_id,
        "batch_number": batch_number,
        "inputs_updated": len(new_inputs),
        "output_updated": output_quantity
    }


# ========== MANUFACTURING DELETE ENDPOINT ==========

@api_router.delete("/manufacturing/batch/{batch_id}")
async def delete_manufacturing_batch(
    batch_id: str,
    current_user: User = Depends(require_role("admin")),
    current_warehouse: str = Depends(get_current_warehouse)
):
    """Delete a manufacturing batch and reverse all inventory changes"""
    # Find existing batch
    existing = await db.manufacturing_batches.find_one({"id": batch_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Manufacturing batch not found")
    
    batch_number = existing['batch_number']
    
    # STEP 1: Delete ALL transactions linked to this batch
    delete_result = await db.transactions.delete_many({
        "$or": [
            {"manufacturing_batch_id": batch_id},
            {"notes": {"$regex": f"^Manufacturing batch {batch_number}"}}
        ]
    })
    
    logging.info(f"Deleted {delete_result.deleted_count} transactions for batch {batch_number}")
    
    # STEP 2: Delete the batch record
    await db.manufacturing_batches.delete_one({"id": batch_id})
    
    # STEP 3: Log audit
    await log_audit(
        user=current_user,
        action="delete",
        resource_type="manufacturing_batch",
        resource_id=batch_id,
        resource_name=batch_number,
        details={
            "inputs_reversed": len(existing.get("inputs", [])),
            "output_reversed": existing.get("output_quantity", 0),
            "transactions_deleted": delete_result.deleted_count
        },
        warehouse=current_warehouse
    )
    
    return {
        "message": "Manufacturing batch deleted successfully",
        "batch_id": batch_id,
        "batch_number": batch_number,
        "transactions_deleted": delete_result.deleted_count,
        "inventory_restored": True
    }


# ========== DATA MIGRATION ENDPOINT (Admin Only) ==========

@api_router.post("/admin/migrate-transaction-warehouses")
async def migrate_transaction_warehouses(
    current_user: User = Depends(require_role("admin"))
):
    """
    One-time migration to fix historical transactions missing the warehouse field.
    This endpoint:
    1. Finds all transactions missing the 'warehouse' field
    2. Looks up the associated product to get its warehouse
    3. Updates the transaction with the correct warehouse
    """
    try:
        # Find transactions missing warehouse field
        missing_warehouse_query = {
            "$or": [
                {"warehouse": None},
                {"warehouse": {"$exists": False}}
            ]
        }
        
        transactions_to_fix = await db.transactions.find(
            missing_warehouse_query,
            {"_id": 0, "id": 1, "product_id": 1}
        ).to_list(10000)
        
        if not transactions_to_fix:
            return {
                "message": "No transactions need migration",
                "fixed_count": 0,
                "failed_count": 0
            }
        
        fixed_count = 0
        failed_count = 0
        failed_ids = []
        
        for trans in transactions_to_fix:
            try:
                # Get the product to find its warehouse
                product = await db.products.find_one(
                    {"id": trans['product_id']},
                    {"_id": 0, "warehouse": 1}
                )
                
                if product and product.get('warehouse'):
                    warehouse = product['warehouse']
                else:
                    # Default to Main Warehouse if product not found
                    warehouse = "Main Warehouse"
                
                # Update the transaction with the warehouse
                result = await db.transactions.update_one(
                    {"id": trans['id']},
                    {"$set": {"warehouse": warehouse}}
                )
                
                if result.modified_count > 0:
                    fixed_count += 1
                else:
                    failed_count += 1
                    failed_ids.append(trans['id'])
                    
            except Exception as e:
                failed_count += 1
                failed_ids.append(trans['id'])
                logging.error(f"Failed to migrate transaction {trans['id']}: {e}")
        
        # Log the migration action
        await log_audit(
            user=current_user,
            action="migrate",
            resource_type="transaction",
            details={
                "action": "warehouse_field_migration",
                "fixed_count": fixed_count,
                "failed_count": failed_count
            }
        )
        
        return {
            "message": f"Migration completed. Fixed {fixed_count} transactions.",
            "fixed_count": fixed_count,
            "failed_count": failed_count,
            "failed_ids": failed_ids[:10] if failed_ids else []  # Only return first 10 failed IDs
        }
        
    except Exception as e:
        logging.error(f"Migration failed: {e}")
        raise HTTPException(status_code=500, detail=f"Migration failed: {str(e)}")

# ========== DATABASE EXPORT DOWNLOAD ==========

@api_router.get("/download/database-export")
async def download_database_export():
    """Download the database export zip file"""
    zip_path = ROOT_DIR / "database_export.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Database export not found")
    
    return FileResponse(
        path=str(zip_path),
        filename="database_export.zip",
        media_type="application/zip"
    )


# Include the router in the main app
app.include_router(api_router)

# Get allowed origins from environment or use defaults
cors_origins_str = os.environ.get('CORS_ORIGINS', '*')
if cors_origins_str == '*':
    allowed_origins = ["*"]
else:
    allowed_origins = [origin.strip() for origin in cors_origins_str.split(',') if origin.strip()]
    # Always include localhost for development
    if "http://localhost:3000" not in allowed_origins:
        allowed_origins.append("http://localhost:3000")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    scheduler.shutdown()
    client.close()
