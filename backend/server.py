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

# Warehouse Models
class Warehouse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    warehouse_name: str
    location: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class WarehouseCreate(BaseModel):
    warehouse_name: str
    location: Optional[str] = None

class WarehouseUpdate(BaseModel):
    warehouse_name: Optional[str] = None
    location: Optional[str] = None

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
    transaction_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None
    # Logistics fields
    driver_name: Optional[str] = None
    driver_contact: Optional[str] = None
    vehicle_number: Optional[str] = None
    created_by: str

class TransactionCreate(BaseModel):
    product_id: str
    vendor_id: str
    transaction_type: str
    quantity: float = Field(gt=0)
    notes: Optional[str] = None
    # Logistics fields (mandatory)
    driver_name: str
    driver_contact: str
    vehicle_number: str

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

@api_router.delete("/admin/warehouses/{warehouse_id}")
async def delete_warehouse(
    warehouse_id: str,
    current_user: User = Depends(require_role("admin"))
):
    result = await db.warehouses.delete_one({"id": warehouse_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return {"message": "Warehouse deleted successfully"}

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
    
    if update_data:
        await db.users.update_one({"user_id": user_id}, {"$set": update_data})
    
    updated_user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if isinstance(updated_user.get('created_at'), str):
        updated_user['created_at'] = datetime.fromisoformat(updated_user['created_at'])
    return updated_user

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
    """Soft delete a category (Admin only)"""
    # Check if any products use this category
    category = await db.categories.find_one({"id": category_id}, {"_id": 0})
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    products_using = await db.products.find_one({"category": category['name']})
    if products_using:
        # Soft delete - just mark as inactive
        await db.categories.update_one({"id": category_id}, {"$set": {"is_active": False}})
        return {"message": "Category deactivated (in use by products)"}
    
    # Hard delete if not in use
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
    current_user: User = Depends(require_role("manager"))
):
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
    
    # Create transaction
    transaction_obj = Transaction(
        **transaction.model_dump(),
        product_name=product['product_name'],
        vendor_name=vendor['vendor_name'],
        created_by=current_user.user_id
    )
    
    doc = transaction_obj.model_dump()
    doc['transaction_date'] = doc['transaction_date'].isoformat()
    await db.transactions.insert_one(doc)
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
    
    # Get warehouse product IDs first
    warehouse_products = await db.products.find({"warehouse": current_warehouse}, {"_id": 0, "id": 1}).to_list(1000)
    warehouse_product_ids = [p['id'] for p in warehouse_products]
    
    # Build query with warehouse filter
    query = {"product_id": {"$in": warehouse_product_ids}}
    if product_id:
        query["product_id"] = product_id
    if vendor_id:
        query["vendor_id"] = vendor_id
    if start_date:
        query["transaction_date"] = {"$gte": start_date}
    if end_date:
        if "transaction_date" in query:
            query["transaction_date"]["$lte"] = end_date
        else:
            query["transaction_date"] = {"$lte": end_date}
    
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
    transactions = await db.transactions.find({}, {"_id": 0}).to_list(10000)
    
    # Get opening stock for current warehouse
    opening_stocks = await db.opening_stock.find({"warehouse": current_warehouse}, {"_id": 0}).to_list(1000)
    opening_stock_map = {os['product_id']: os['quantity'] for os in opening_stocks}
    
    inventory = []
    for product in products:
        product_transactions = [t for t in transactions if t['product_id'] == product['id']]
        
        # Get opening stock for this product
        opening_qty = opening_stock_map.get(product['id'], 0.0)
        
        in_stock = sum(t['quantity'] for t in product_transactions if t['transaction_type'] == 'in')
        out_stock = sum(t['quantity'] for t in product_transactions if t['transaction_type'] == 'out')
        
        # Current stock = Opening Stock + In Stock - Out Stock
        current_stock = opening_qty + in_stock - out_stock
        
        latest_vendor = "N/A"
        if product_transactions:
            sorted_transactions = sorted(product_transactions, key=lambda x: x.get('transaction_date', ''), reverse=True)
            latest_vendor = sorted_transactions[0].get('vendor_name', 'N/A')
        
        inventory.append({
            "id": product['id'],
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
        
        # Calculate current stock for this input
        pipeline = [
            {"$match": {"product_id": input_item['product_id']}},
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
            "notes": f"Used in manufacturing batch {batch_number}",
            "driver_name": "N/A - Internal",
            "driver_contact": "N/A",
            "vehicle_number": "N/A",
            "created_by": current_user.user_id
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
        "notes": f"Output from manufacturing batch {batch_number}" + (f" (Process loss: {batch.process_loss} kg)" if batch.process_loss > 0 else ""),
        "driver_name": "N/A - Internal",
        "driver_contact": "N/A",
        "vehicle_number": "N/A",
        "created_by": current_user.user_id
    }
    await db.transactions.insert_one(output_trans_doc)
    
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
