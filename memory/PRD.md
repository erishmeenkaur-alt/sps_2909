# SPS GROUPS - Inventory Management System PRD

## Original Problem Statement
Build a comprehensive inventory management system for SPS Groups with multi-warehouse support, user roles, product/vendor masters, transaction logging, and reporting. Extended with five major features: Warehouse Reset, Logistics Tracking, Multilingual Support, Category Master, and Manufacturing Module.

## Product Requirements

### Core Features (P0 - Complete)
1. **Multi-user Authentication** - Admin, Manager, Viewer roles with warehouse assignment
2. **Multi-warehouse Management** - Create, manage, and switch between warehouses
3. **Product & Vendor Masters** - CRUD operations for products and vendors
4. **Transaction Logging** - Stock In/Out with full audit trail
5. **Inventory Tracking** - Real-time stock levels with opening stock support
6. **Reporting** - Filterable transaction reports with Excel export
7. **Challan Printing** - Delivery notes for Out stock transactions

### New Features (P0 - Complete as of Jan 21, 2026)
1. **Admin Warehouse Reset** - Secure password-protected transaction reset
2. **Enhanced Logistics Tracking** - Driver Name, Contact Number, Vehicle Number (mandatory fields)
3. **Multilingual Support** - English, Hindi (हिंदी), Punjabi (ਪੰਜਾਬੀ)
4. **Product Category Master** - Admin-only category management with Active/Inactive status
5. **Manufacturing Module** - Raw material to finished goods conversion with process loss tracking

## Tech Stack
- **Frontend**: React + Shadcn/UI + TailwindCSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT with session cookies
- **Integrations**: Google Sheets API (backup), Google Auth

## User Roles
| Role | Permissions |
|------|-------------|
| Admin | Full access: Users, Warehouses, Categories, Reset, All CRUD |
| Manager | Transactions, Products, Vendors, Manufacturing, Reports |
| Viewer | Read-only: Dashboard, Inventory, Reports |

## Key API Endpoints
- `/api/auth/login` - User authentication with warehouse selection
- `/api/categories` - Category Master CRUD
- `/api/manufacturing/batch` - Create manufacturing batch
- `/api/manufacturing/batches` - List manufacturing history
- `/api/admin/warehouses/{warehouse}/reset` - Reset warehouse transactions (password required)
- `/api/transactions` - Enhanced with logistics fields

## Data Models

### Products
```json
{
  "id": "string",
  "product_name": "string",
  "category": "string",
  "opening_stock": {"warehouse_name": quantity},
  "warehouse": "string"
}
```

### Transactions
```json
{
  "id": "string",
  "product_id": "string",
  "vendor_id": "string",
  "transaction_type": "in|out",
  "quantity": "number",
  "driver_name": "string",
  "driver_contact": "string",
  "vehicle_number": "string",
  "notes": "string"
}
```

### Categories
```json
{
  "id": "string",
  "name": "string",
  "description": "string",
  "is_active": "boolean"
}
```

### Manufacturing Batches
```json
{
  "id": "string",
  "batch_number": "string",
  "inputs": [{"product_id": "string", "quantity": "number"}],
  "output_product_id": "string",
  "output_quantity": "number",
  "process_loss": "number",
  "process_loss_notes": "string",
  "batch_date": "datetime"
}
```

## What's Been Implemented

### January 21, 2026
- ✅ **Warehouse Reset Feature** - Password-protected modal, admin verification
- ✅ **Logistics Tracking** - Mandatory Driver Name, Contact, Vehicle Number fields
- ✅ **Multilingual Support** - EN/HI/PA translations on login and dashboard
- ✅ **Category Master** - Admin CRUD with status management
- ✅ **Manufacturing Module** - Batch creation, process loss tracking, inventory deductions
- ✅ **Dashboard Language Selector** - Change language without re-login
- ✅ **Bug Fix** - MongoDB ObjectId serialization in manufacturing endpoint

### Previous Sessions
- ✅ Multi-warehouse management refactor
- ✅ Challan printing with multi-transaction support
- ✅ Opening stock feature
- ✅ Deployment readiness (CORS, env variables)
- ✅ Pagination for performance
- ✅ User creation bug fix

## Prioritized Backlog

### P1 (Nice to Have)
- [ ] Refactor Dashboard.js monolith (~1500+ lines) into smaller components
- [ ] Add more dashboard analytics
- [ ] Batch import/export for products

### P2 (Future)
- [ ] Mobile responsive optimization
- [ ] Push notifications for low stock
- [ ] Audit log viewer for admins

## Test Credentials
- **Admin**: pawandeep / Rasleen@123
- **Default Warehouse**: Main Warehouse

## Warehouses
- Main Warehouse (Amritsar, Punjab)
- Dal Mandi (1158 Kanak Mandi)
- Galwali Gate (21 amritsar)
- Chowk Frid (Amritsar)

## Default Categories
- Millets, Flours, Grains, Pulses, Oil, Spices, Finished Goods

## Last Updated
January 21, 2026
