# SPS Groups - Production Database Export

This folder contains a complete export of the **PRODUCTION MongoDB Atlas** database for the SPS Groups Inventory Management System.

## Export Information
- **Export Date:** July 30, 2026
- **Source:** MongoDB Atlas (Production)
- **Cluster:** `sps.yjafqqc.mongodb.net`
- **Database:** `test_database`
- **Total Collections:** 16
- **Total Documents:** 926

## Production MongoDB Connection String
```
mongodb+srv://spsuser:SecretPass123@sps.yjafqqc.mongodb.net/test_database?retryWrites=true&w=majority
```

## Collections Summary

| Collection | Documents | Description |
|------------|-----------|-------------|
| `transactions` | 98 | Inventory transactions (Stock In/Out) |
| `audit_logs` | 390 | System audit trail |
| `user_sessions` | 337 | Active user sessions |
| `manufacturing_batches` | 30 | Manufacturing/processing batches |
| `products` | 17 | Product master data |
| `challans` | 13 | Delivery challans |
| `categories` | 9 | Product categories |
| `local_backups` | 8 | Backup metadata |
| `user_warehouses` | 8 | User-warehouse assignments |
| `users` | 5 | User accounts |
| `warehouses` | 4 | Warehouse locations |
| `vendors` | 3 | Vendor/supplier data |
| `archived_items` | 1 | Archived master data |
| `opening_stock` | 1 | Opening stock entries |
| `user_preferences` | 1 | User preferences |
| `password_reset_tokens` | 1 | Password reset tokens |

## Latest Transactions (as of July 30, 2026)

| Date/Time | Type | Quantity | Product | Warehouse |
|-----------|------|----------|---------|-----------|
| Jul 30, 05:54 | IN | 1,500 kg | makki atta | Main Warehouse |
| Jul 30, 00:26 | OUT | 300 kg | makki atta | Main Warehouse |
| Jul 29, 13:10 | OUT | 5 kg | RAGI | Main Warehouse |
| Jul 29, 13:10 | IN | 4 kg | Moong Dal | Main Warehouse |
| Jul 29, 13:10 | OUT | 3 kg | RAGI | Main Warehouse |

## Files Included

### Individual Collection Files
- `archived_items.json` (1 doc)
- `audit_logs.json` (390 docs)
- `categories.json` (9 docs)
- `challans.json` (13 docs)
- `local_backups.json` (8 docs)
- `manufacturing_batches.json` (30 docs)
- `opening_stock.json` (1 doc)
- `password_reset_tokens.json` (1 doc)
- `products.json` (17 docs)
- `transactions.json` (98 docs)
- `user_preferences.json` (1 doc)
- `user_sessions.json` (337 docs)
- `user_warehouses.json` (8 docs)
- `users.json` (5 docs)
- `vendors.json` (3 docs)
- `warehouses.json` (4 docs)

### Combined File
- `full_database_dump.json` - All collections in one file

## Importing to a New MongoDB Atlas Cluster

### Using mongoimport CLI
```bash
# Set your new Atlas connection string
NEW_ATLAS_URI="mongodb+srv://newuser:newpass@newcluster.mongodb.net/sps_inventory"

# Import each collection
mongoimport --uri "$NEW_ATLAS_URI" --collection users --file users.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection products --file products.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection vendors --file vendors.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection warehouses --file warehouses.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection categories --file categories.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection transactions --file transactions.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection challans --file challans.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection manufacturing_batches --file manufacturing_batches.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection user_warehouses --file user_warehouses.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection audit_logs --file audit_logs.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection user_sessions --file user_sessions.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection local_backups --file local_backups.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection archived_items --file archived_items.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection opening_stock --file opening_stock.json --jsonArray
mongoimport --uri "$NEW_ATLAS_URI" --collection user_preferences --file user_preferences.json --jsonArray
```

### Using Python Script
```python
from pymongo import MongoClient
import json

NEW_ATLAS_URI = "mongodb+srv://newuser:newpass@newcluster.mongodb.net/"
DB_NAME = "sps_inventory"

client = MongoClient(NEW_ATLAS_URI)
db = client[DB_NAME]

files = [
    "users", "products", "vendors", "warehouses", "categories",
    "transactions", "challans", "manufacturing_batches", "user_warehouses",
    "audit_logs", "user_sessions", "local_backups", "archived_items",
    "opening_stock", "user_preferences", "password_reset_tokens"
]

for collection_name in files:
    with open(f"{collection_name}.json", "r") as f:
        data = json.load(f)
        if data:
            db[collection_name].insert_many(data)
            print(f"Imported {len(data)} docs to {collection_name}")

client.close()
```

## Test Credentials

| Username | Password | Role |
|----------|----------|------|
| pawandeep | Rasleen@123 | admin |

## Warehouses

| Name | Location |
|------|----------|
| Main Warehouse | Amritsar, Punjab |
| Dal Mandi | 1158 Kanak Mandi |
| Galwali Gate | 21 Amritsar |
| Chowk Frid | Amritsar |
