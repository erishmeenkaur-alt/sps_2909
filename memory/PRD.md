# SPS GROUPS - Inventory Management System PRD

## Original Problem Statement
Build a comprehensive inventory management system for SPS Groups with multi-warehouse support, user roles, product/vendor masters, transaction logging, and reporting.

## Product Requirements

### Core Features (P0 - Complete)
1. **Multi-user Authentication** - Admin, Manager, Viewer roles with warehouse assignment
2. **Multi-warehouse Management** - Create, manage, and switch between warehouses
3. **Product & Vendor Masters** - CRUD operations for products and vendors
4. **Transaction Logging** - Stock In/Out with full audit trail
5. **Inventory Tracking** - Real-time stock levels with opening stock support
6. **Reporting** - Filterable transaction reports with Excel export
7. **Challan Printing** - Delivery notes with page size options (A4, A3, POS)

### Manufacturing Module (P0 - Complete)
1. **Create Manufacturing Batch** - Convert raw materials to finished goods
2. **Edit Manufacturing Batch** - Update quantities with automatic inventory recalculation
3. **Delete Manufacturing Batch** - Reverse all inventory changes (Admin only)
4. **Process Loss Tracking** - Record loss during manufacturing
5. **Transaction Linkage** - Reliable `manufacturing_batch_id` field for tracking

## Tech Stack
- **Frontend**: React + Shadcn/UI + TailwindCSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT with session cookies
- **Email**: Resend API (for password reset)
- **Integrations**: Google Sheets API (cloud backup), Google Auth

## Key API Endpoints

### Manufacturing (Updated Feb 12, 2026)
- `POST /api/manufacturing/batch` - Create batch (deducts raw materials, adds finished goods)
- `PUT /api/manufacturing/batch/{batch_id}` - Update batch (reverses old, applies new)
- `DELETE /api/manufacturing/batch/{batch_id}` - Delete batch (Admin only, reverses all inventory)
- `GET /api/manufacturing/batches` - List all batches
- `GET /api/manufacturing/batch/{batch_id}` - Get batch details

### Challan Management
- `POST /api/challans/save` - Save a challan to database
- `GET /api/challans` - List saved challans with filters
- `GET /api/challans/{challan_id}` - Get single challan details
- `DELETE /api/challans/{challan_id}` - Delete challan (admin only)

## Data Models

### Transaction (Updated)
```json
{
  "id": "string",
  "product_id": "string",
  "product_name": "string",
  "vendor_id": "string",
  "vendor_name": "string",
  "transaction_type": "in|out",
  "quantity": "float",
  "transaction_date": "datetime",
  "notes": "string",
  "driver_name": "string",
  "driver_contact": "string",
  "vehicle_number": "string",
  "warehouse": "string",
  "manufacturing_batch_id": "string|null",  // NEW - Links to manufacturing batch
  "created_by": "string"
}
```

### Manufacturing Batch
```json
{
  "id": "string",
  "batch_number": "MFG-XXX-00001",
  "warehouse": "string",
  "inputs": [{"product_id", "product_name", "quantity"}],
  "output_product_id": "string",
  "output_product_name": "string",
  "output_quantity": "float",
  "process_loss": "float",
  "process_loss_notes": "string",
  "batch_date": "datetime",
  "status": "completed",
  "created_by": "string",
  "updated_by": "string|null",
  "updated_at": "datetime|null"
}
```

## What's Been Implemented

### February 12, 2026 (Session 6 - Iteration 9)
- ✅ **Manufacturing-Inventory Integration Fix**
  - Added `manufacturing_batch_id` field to Transaction model for reliable linking
  - Fixed warehouse filter in stock calculations during CREATE
  - Rewrote UPDATE to properly delete old transactions and create new ones
  - Added DELETE endpoint that reverses all inventory changes (Admin only)
  - UI: Delete button visible for admin users in Manufacturing tab

### February 11, 2026 (Session 5 - Iteration 8)
- ✅ **Manufacturing Edit Fix** - Now uses PUT to update existing batch
- ✅ **Challan Save Workflow** - Print by default, explicit Save button
- ✅ **View Saved Challans** - New modal with filters and pagination

### Previous Sessions
- ✅ Data Migration for historical transactions
- ✅ Print Challan page sizes (A4, A3, POS)
- ✅ User/Warehouse Enable/Disable
- ✅ Category/Warehouse deletion constraints
- ✅ Negative inventory prevention
- ✅ Forgot Password via Email
- ✅ Audit Logs with 30-day retention
- ✅ Local Backup & Restore
- ✅ Multi-warehouse management
- ✅ Multilingual Support (EN/HI/PA)

## Root Cause Analysis: Manufacturing-Inventory Bug

### Issues Found:
1. **Missing warehouse filter** - Stock calculation didn't filter by warehouse
2. **Fragile transaction deletion** - Used note text matching instead of ID
3. **No DELETE endpoint** - Could not reverse manufacturing changes
4. **Missing batch linkage** - Transactions had no reliable link to batch

### Fixes Applied:
1. Added `warehouse: current_warehouse` to stock aggregation pipeline
2. Added `manufacturing_batch_id` field to Transaction model
3. Transactions now link to batch via `manufacturing_batch_id`
4. UPDATE deletes using `$or: [manufacturing_batch_id, notes regex]`
5. Added DELETE endpoint at `/api/manufacturing/batch/{batch_id}`

## Environment Variables Required

### Backend (.env)
- `MONGO_URL` - MongoDB connection string
- `DB_NAME` - Database name
- `DEFAULT_ADMIN_USERNAME` - Admin username
- `DEFAULT_ADMIN_PASSWORD` - Admin password
- `RESEND_API_KEY` - (Optional) For password reset emails

## Test Credentials
- **Admin**: pawandeep / Rasleen@123
- **Default Warehouse**: Main Warehouse

## Test Reports
- `/app/test_reports/iteration_9.json` - Latest comprehensive test (100% pass rate)

## Prioritized Backlog

### P1 (Nice to Have)
- [ ] Refactor Dashboard.js monolith (~1900+ lines)
- [ ] Add more dashboard analytics/charts
- [ ] Batch import/export for products
- [ ] Automated pytest tests for business rules

### P2 (Future)
- [ ] Mobile responsive optimization
- [ ] Push notifications for low stock
- [ ] Role-based access control refinement

## MOCKED Features
- **Email sending** - Resend API key not configured

## Last Updated
February 12, 2026
