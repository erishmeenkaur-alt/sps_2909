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

### Enhancement Phase 1 (P0 - Complete July 29, 2026)
1. **Multi-Product Delivery Challan** - Select multiple OUT transactions with checkboxes, consolidated printing
2. **Universal Search & Sorting** - Search bars and sortable columns across all modules
3. **Enhanced Challan** - Rate/Amount columns, customer validation (same vendor check)
4. **Select All functionality** - Checkbox in transaction table header

### Enhancement Phase 2 (P0 - Complete July 29, 2026)
1. **Inventory Reports Module** - 5 report types with exports (PDF, Excel, CSV)
   - Current Stock Report
   - Product-wise Stock Report
   - Vendor-wise Inventory Report
   - Low Stock Report
   - Date-wise Inventory Report
2. **Inventory Statements Module** - Bank statement-style balance sheet
   - Running balance calculations
   - Filter by Product, Vendor, Date range
   - Export to PDF, Excel, CSV, Text

## Tech Stack
- **Frontend**: React + Shadcn/UI + TailwindCSS + jsPDF + xlsx
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT with session cookies
- **Email**: Resend API (for password reset)
- **Integrations**: Google Sheets API (cloud backup), Google Auth

## Key API Endpoints

### Manufacturing
- `POST /api/manufacturing/batch` - Create batch (deducts raw materials, adds finished goods)
- `PUT /api/manufacturing/batch/{batch_id}` - Update batch (reverses old, applies new)
- `DELETE /api/manufacturing/batch/{batch_id}` - Delete batch (Admin only, reverses all inventory)
- `GET /api/manufacturing/batches` - List all batches
- `GET /api/manufacturing/batch/{batch_id}` - Get batch details

### Challan Management
- `POST /api/challans/save` - Save a challan to database (supports multi-product with rates/amounts)
- `GET /api/challans` - List saved challans with filters
- `GET /api/challans/{challan_id}` - Get single challan details
- `GET /api/challans/check-saved` - Check if transactions already have a saved challan
- `DELETE /api/challans/{challan_id}` - Delete challan (admin only)

## Data Models

### Transaction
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
  "manufacturing_batch_id": "string|null",
  "created_by": "string"
}
```

### Challan (Updated)
```json
{
  "id": "string",
  "challan_number": "CH-XXXXXXXX",
  "from_warehouse": "string",
  "from_location": "string",
  "to_name": "string",
  "to_address": "string",
  "to_phone": "string",
  "to_gst": "string",
  "vehicle_number": "string",
  "driver_name": "string",
  "driver_phone": "string",
  "items": [{
    "product_id": "string",
    "product_name": "string",
    "category": "string",
    "quantity": "float",
    "unit": "kg",
    "rate": "float",
    "amount": "float",
    "sku": "string",
    "transaction_id": "string"
  }],
  "total_quantity": "float",
  "total_amount": "float",
  "transaction_ids": ["string"],
  "page_size": "A4|A3|POS",
  "status": "saved|printed",
  "notes": "string",
  "created_by": "string",
  "warehouse": "string",
  "challan_date": "datetime",
  "created_at": "datetime"
}
```

## What's Been Implemented

### July 29, 2026 (Session 7 - Major Enhancement)
- ✅ **Multi-Product Delivery Challan**
  - Checkbox selection for OUT transactions
  - Select All checkbox in table header
  - Print Challan (N) button showing selected count
  - Rate/Amount columns in challan
  - Same vendor validation (prevents mixing customers)
  
- ✅ **Universal Search & Sorting**
  - Search bars in Products, Vendors, Transactions, Inventory tabs
  - Sortable column headers with visual indicators (arrows)
  - Real-time filtering as user types
  - Performance optimized with useMemo

- ✅ **Inventory Reports Module**
  - Current Stock Report with opening/in/out/balance
  - Product-wise Stock Report
  - Vendor-wise Inventory Report
  - Low Stock Alert Report (threshold: 500kg)
  - Date-wise Inventory Movement
  - Export dropdown (PDF, Excel, CSV)

- ✅ **Inventory Statements Module**
  - Bank statement-style layout
  - Filter by Product, Vendor, Date range
  - Summary cards (Opening, Total In, Total Out, Closing Balance)
  - Running balance calculation
  - Export to PDF, Excel, CSV, Text

### February 12, 2026 (Session 6 - Manufacturing Fix)
- ✅ Fixed Manufacturing Edit creating duplicates
- ✅ Added DELETE endpoint for manufacturing batches
- ✅ Inventory sync on Create/Edit/Delete

### February 11, 2026 (Session 5 - Challan Workflow)
- ✅ Print-only by default (no auto-save)
- ✅ Explicit "Save Challan" button
- ✅ "View Saved Challans" modal

## Pending/Future Tasks (P1/P2)

### P1 - Archive Functionality
- Archive system for Products, Vendors, Categories
- Restore and Permanent Delete options
- New "Archive Data" tab under Master Data

### P1 - Transaction Edit Functionality
- Edit existing transactions with audit trail
- Automatic inventory recalculation
- Edited badge indicator

### P2 - Dashboard Refactoring
- Break down Dashboard.js (2400+ lines) into smaller components
- Create separate files for each tab (Inventory, Products, Transactions, etc.)

### P2 - Automated Testing
- Create pytest files in /app/backend/tests
- Regression testing for inventory calculations

## Test Credentials
- **Admin**: pawandeep / Rasleen@123
- **Warehouse**: Main Warehouse (has data), Galwali Gate (empty)

## Files of Reference
- `/app/frontend/src/components/Dashboard.js` - Main component with search/sort
- `/app/frontend/src/components/InventoryReports.jsx` - Reports module
- `/app/frontend/src/components/InventoryStatements.jsx` - Statements module
- `/app/frontend/src/components/PrintChallan.js` - Multi-product challan
- `/app/backend/server.py` - All APIs including enhanced challan
