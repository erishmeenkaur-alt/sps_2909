from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# ========== MODELS ==========

# Product Models (Master Data)
class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_name: str
    category: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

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

class TransactionCreate(BaseModel):
    product_id: str
    vendor_id: str
    transaction_type: str
    quantity: float = Field(gt=0)
    notes: Optional[str] = None


# ========== PRODUCT ROUTES (Master Data) ==========

@api_router.post("/products", response_model=Product)
async def create_product(product: ProductCreate):
    # Validate product name is not empty
    if not product.product_name or not product.product_name.strip():
        raise HTTPException(status_code=422, detail="Product name cannot be empty")
    
    # Check if product already exists
    existing = await db.products.find_one({"product_name": product.product_name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Product with this name already exists")
    
    product_obj = Product(**product.model_dump())
    doc = product_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.products.insert_one(doc)
    return product_obj

@api_router.get("/products", response_model=List[Product])
async def get_products():
    products = await db.products.find({}, {"_id": 0}).to_list(1000)
    
    for product in products:
        if isinstance(product.get('created_at'), str):
            product['created_at'] = datetime.fromisoformat(product['created_at'])
    
    return products

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if isinstance(product.get('created_at'), str):
        product['created_at'] = datetime.fromisoformat(product['created_at'])
    
    return product

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, product_update: ProductUpdate):
    existing_product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = {k: v for k, v in product_update.model_dump().items() if v is not None}
    
    if update_data:
        await db.products.update_one({"id": product_id}, {"$set": update_data})
    
    updated_product = await db.products.find_one({"id": product_id}, {"_id": 0})
    
    if isinstance(updated_product.get('created_at'), str):
        updated_product['created_at'] = datetime.fromisoformat(updated_product['created_at'])
    
    return updated_product

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str):
    # Check if product has transactions
    transactions = await db.transactions.find_one({"product_id": product_id})
    if transactions:
        raise HTTPException(status_code=400, detail="Cannot delete product with existing transactions")
    
    result = await db.products.delete_one({"id": product_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {"message": "Product deleted successfully"}


# ========== VENDOR ROUTES (Master Data) ==========

@api_router.post("/vendors", response_model=Vendor)
async def create_vendor(vendor: VendorCreate):
    # Check if vendor already exists
    existing = await db.vendors.find_one({"vendor_name": vendor.vendor_name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Vendor with this name already exists")
    
    vendor_obj = Vendor(**vendor.model_dump())
    doc = vendor_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.vendors.insert_one(doc)
    return vendor_obj

@api_router.get("/vendors", response_model=List[Vendor])
async def get_vendors():
    vendors = await db.vendors.find({}, {"_id": 0}).to_list(1000)
    
    for vendor in vendors:
        if isinstance(vendor.get('created_at'), str):
            vendor['created_at'] = datetime.fromisoformat(vendor['created_at'])
    
    return vendors

@api_router.get("/vendors/{vendor_id}", response_model=Vendor)
async def get_vendor(vendor_id: str):
    vendor = await db.vendors.find_one({"id": vendor_id}, {"_id": 0})
    
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    if isinstance(vendor.get('created_at'), str):
        vendor['created_at'] = datetime.fromisoformat(vendor['created_at'])
    
    return vendor

@api_router.put("/vendors/{vendor_id}", response_model=Vendor)
async def update_vendor(vendor_id: str, vendor_update: VendorUpdate):
    existing_vendor = await db.vendors.find_one({"id": vendor_id}, {"_id": 0})
    if not existing_vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    update_data = {k: v for k, v in vendor_update.model_dump().items() if v is not None}
    
    if update_data:
        await db.vendors.update_one({"id": vendor_id}, {"$set": update_data})
    
    updated_vendor = await db.vendors.find_one({"id": vendor_id}, {"_id": 0})
    
    if isinstance(updated_vendor.get('created_at'), str):
        updated_vendor['created_at'] = datetime.fromisoformat(updated_vendor['created_at'])
    
    return updated_vendor

@api_router.delete("/vendors/{vendor_id}")
async def delete_vendor(vendor_id: str):
    # Check if vendor has transactions
    transactions = await db.transactions.find_one({"vendor_id": vendor_id})
    if transactions:
        raise HTTPException(status_code=400, detail="Cannot delete vendor with existing transactions")
    
    result = await db.vendors.delete_one({"id": vendor_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    return {"message": "Vendor deleted successfully"}


# ========== TRANSACTION ROUTES ==========

@api_router.post("/transactions", response_model=Transaction)
async def create_transaction(transaction: TransactionCreate):
    # Validate product exists first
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
    
    # Create transaction with product and vendor names
    transaction_obj = Transaction(
        **transaction.model_dump(),
        product_name=product['product_name'],
        vendor_name=vendor['vendor_name']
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
    sort_by: Optional[str] = Query("date", regex="^(date|product|vendor)$")
):
    query = {}
    
    if product_id:
        query["product_id"] = product_id
    if vendor_id:
        query["vendor_id"] = vendor_id
    
    transactions = await db.transactions.find(query, {"_id": 0}).to_list(10000)
    
    # Convert ISO strings to datetime
    for transaction in transactions:
        if isinstance(transaction.get('transaction_date'), str):
            transaction['transaction_date'] = datetime.fromisoformat(transaction['transaction_date'])
    
    # Filter by date range if provided
    if start_date:
        start = datetime.fromisoformat(start_date)
        transactions = [t for t in transactions if t['transaction_date'] >= start]
    if end_date:
        end = datetime.fromisoformat(end_date)
        transactions = [t for t in transactions if t['transaction_date'] <= end]
    
    # Sort transactions
    if sort_by == "date":
        transactions.sort(key=lambda x: x['transaction_date'], reverse=True)
    elif sort_by == "product":
        transactions.sort(key=lambda x: x['product_name'])
    elif sort_by == "vendor":
        transactions.sort(key=lambda x: x['vendor_name'])
    
    return transactions

@api_router.delete("/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str):
    result = await db.transactions.delete_one({"id": transaction_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    return {"message": "Transaction deleted successfully"}


# ========== INVENTORY ROUTES (Calculated from transactions) ==========

@api_router.get("/inventory")
async def get_inventory():
    # Get all products
    products = await db.products.find({}, {"_id": 0}).to_list(1000)
    
    # Get all transactions
    transactions = await db.transactions.find({}, {"_id": 0}).to_list(10000)
    
    inventory = []
    
    for product in products:
        product_transactions = [t for t in transactions if t['product_id'] == product['id']]
        
        in_stock = sum(t['quantity'] for t in product_transactions if t['transaction_type'] == 'in')
        out_stock = sum(t['quantity'] for t in product_transactions if t['transaction_type'] == 'out')
        current_stock = in_stock - out_stock
        
        # Get latest vendor from recent transaction
        latest_vendor = "N/A"
        if product_transactions:
            sorted_transactions = sorted(product_transactions, key=lambda x: x.get('transaction_date', ''), reverse=True)
            latest_vendor = sorted_transactions[0].get('vendor_name', 'N/A')
        
        inventory.append({
            "id": product['id'],
            "product_name": product['product_name'],
            "category": product['category'],
            "in_stock": in_stock,
            "out_stock": out_stock,
            "current_stock": current_stock,
            "vendor": latest_vendor,
            "threshold": current_stock * 0.1  # 10% threshold
        })
    
    return inventory


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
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
    client.close()