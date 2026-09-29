# SPS Groups - Database Export

This folder contains a complete export of the MongoDB database for the SPS Groups Inventory Management System.

## Export Date
Generated: September 29, 2026

## Database Information
- **Database Name:** test_database
- **Source:** Local MongoDB (container instance)
- **Total Collections:** 13
- **Total Documents:** 617

## Collections Summary

| Collection | Documents | Description |
|------------|-----------|-------------|
| `audit_logs` | 262 | System audit trail for all user actions |
| `categories` | 9 | Product categories (Millets, Flours, Pulses, etc.) |
| `challans` | 4 | Delivery challans/invoices |
| `local_backups` | 7 | Local backup metadata |
| `manufacturing_batches` | 15 | Manufacturing/processing batch records |
| `password_reset_tokens` | 1 | Password reset token storage |
| `products` | 16 | Product master data |
| `transactions` | 60 | Inventory transactions (Stock In/Out) |
| `user_sessions` | 222 | Active user sessions |
| `user_warehouses` | 8 | User-to-warehouse assignments |
| `users` | 5 | User accounts |
| `vendors` | 4 | Vendor/supplier master data |
| `warehouses` | 4 | Warehouse locations |

## Files

### Individual Collection Files
Each collection is exported as a separate JSON file:
- `audit_logs.json`
- `categories.json`
- `challans.json`
- `local_backups.json`
- `manufacturing_batches.json`
- `password_reset_tokens.json`
- `products.json`
- `transactions.json`
- `user_sessions.json`
- `user_warehouses.json`
- `users.json`
- `vendors.json`
- `warehouses.json`

### Combined Dump
- `full_database_dump.json` - All collections in a single file

## Importing to MongoDB Atlas

### Option 1: Using MongoDB Compass
1. Open MongoDB Compass
2. Connect to your Atlas cluster
3. Select or create the target database
4. For each collection:
   - Click "Add Data" > "Import JSON or CSV"
   - Select the corresponding `.json` file
   - Click "Import"

### Option 2: Using mongoimport CLI
```bash
# Import individual collections
mongoimport --uri "mongodb+srv://username:password@cluster.mongodb.net/database_name" \
  --collection users --file users.json --jsonArray

mongoimport --uri "mongodb+srv://username:password@cluster.mongodb.net/database_name" \
  --collection products --file products.json --jsonArray

# Repeat for each collection...
```

### Option 3: Using Python Script
```python
from pymongo import MongoClient
import json

# Connect to Atlas
client = MongoClient("mongodb+srv://username:password@cluster.mongodb.net/")
db = client["your_database_name"]

# Import each collection
collections = ["users", "products", "vendors", "warehouses", "categories", 
               "transactions", "challans", "manufacturing_batches", 
               "user_warehouses", "audit_logs", "local_backups", "user_sessions"]

for collection_name in collections:
    with open(f"{collection_name}.json", "r") as f:
        data = json.load(f)
        if data:
            # Remove _id to let MongoDB generate new ones, or keep them
            db[collection_name].insert_many(data)
            print(f"Imported {len(data)} documents to {collection_name}")
```

## Important Notes

1. **Password Hashes:** User passwords are stored as bcrypt hashes. They will work as-is after import.

2. **ObjectId Fields:** The `_id` fields contain MongoDB ObjectIds as strings. When importing:
   - You can keep them as-is (string IDs work fine)
   - Or remove `_id` fields to let MongoDB generate new ObjectIds

3. **Date Fields:** All dates are in ISO 8601 format and should be parsed correctly.

4. **Environment Variables:** After importing to Atlas, update your backend `.env`:
   ```
   MONGO_URL="mongodb+srv://YOUR_USER:YOUR_PASS@YOUR_CLUSTER.mongodb.net/YOUR_DB?retryWrites=true&w=majority"
   DB_NAME="YOUR_DB_NAME"
   ```

## Test Credentials (After Import)

| Username | Password | Role |
|----------|----------|------|
| pawandeep | Rasleen@123 | admin |
| spsinghandsons@gmail.com | (set via app) | manager |
| karandeep@gmail.com | (set via app) | manager |

## Warehouses

| Name | Location |
|------|----------|
| Main Warehouse | Amritsar, Punjab |
| Dal Mandi | 1158 Kanak Mandi |
| Galwali Gate | 21 Amritsar |
| Chowk Frid | Amritsar |
