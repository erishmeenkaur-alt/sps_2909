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
   - Low Stock Report (threshold: 500kg)
   - Date-wise Inventory Report
2. **Inventory Statements Module** - Bank statement-style balance sheet
   - Running balance calculations
   - Filter by Product, Vendor, Date range
   - Export to PDF, Excel, CSV, Text

### Enhancement Phase 3 (P0 - Complete July 29, 2026)
1. **Archive Functionality** - Full archive system for master data
   - Archive Products, Vendors, Categories
   - Restore archived items
   - Permanent delete (Admin only)
   - Archive tab under Master Data
2. **Transaction Edit** - Edit existing transactions
   - Edit button on each transaction
   - Full audit trail with edit history
   - "Edited" badge for modified transactions
   - View edit history dialog

## Tech Stack
- **Frontend**: React + Shadcn/UI + TailwindCSS + jsPDF + xlsx
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT with session cookies
- **Email**: Resend API (for password reset)
- **Integrations**: Google Sheets API (cloud backup), Google Auth

## Key API Endpoints

### Manufacturing
- `POST /api/manufacturing/batch` - Create batch
- `PUT /api/manufacturing/batch/{batch_id}` - Update batch
- `DELETE /api/manufacturing/batch/{batch_id}` - Delete batch

### Challan Management
- `POST /api/challans/save` - Save challan (multi-product with rates/amounts)
- `GET /api/challans` - List saved challans
- `DELETE /api/challans/{challan_id}` - Delete challan

### Transaction Edit (NEW)
- `PUT /api/transactions/{transaction_id}` - Edit transaction with audit trail
- `GET /api/transactions/{transaction_id}/history` - Get edit history

### Archive System (NEW)
- `POST /api/archive/items?item_type=product|vendor|category` - Archive items
- `GET /api/archive/items` - List archived items with filters
- `POST /api/archive/restore/{archive_id}` - Restore archived item
- `DELETE /api/archive/{archive_id}` - Permanent delete (Admin only)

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
  "rate": "float",
  "amount": "float",
  "transaction_date": "datetime",
  "notes": "string",
  "driver_name": "string",
  "driver_contact": "string",
  "vehicle_number": "string",
  "warehouse": "string",
  "manufacturing_batch_id": "string|null",
  "created_by": "string",
  "is_edited": "boolean",
  "edit_history": "array",
  "last_edited_by": "string|null",
  "last_edited_at": "datetime|null"
}
```

### ArchivedItem (NEW)
```json
{
  "id": "string",
  "original_id": "string",
  "item_type": "product|vendor|category",
  "item_data": "object",
  "archived_by": "string",
  "archived_by_name": "string",
  "archived_at": "datetime",
  "warehouse": "string",
  "reason": "string|null"
}
```

## What's Been Implemented

### July 29, 2026 - Major Enhancement Session
- ✅ **Multi-Product Delivery Challan** with checkbox selection
- ✅ **Universal Search & Sorting** across all modules
- ✅ **Inventory Reports Module** (5 report types)
- ✅ **Inventory Statements Module** (bank statement style)
- ✅ **Archive Functionality** with restore/delete
- ✅ **Transaction Edit** with full audit trail

### July 30, 2026 - Bug Fixes
- ✅ **Bug Fix 1**: Transaction Edit was failing with AttributeError (User model has `name`, not `full_name`)
- ✅ **Bug Fix 2**: Statement PDF Download was broken due to jspdf-autotable v5 API change (doc.autoTable → autoTable(doc, opts))
- ✅ **Bug Fix 3**: Statement Running Balance now properly starts with Opening Balance calculated for selected date range
- ✅ **Additional Fix**: Fixed all `full_name` references in archive/restore/audit log endpoints
- ✅ **Testing**: Added pytest test suite at `/app/backend/tests/test_transaction_edit_and_statement.py`

### July 30, 2026 - UI/UX Corrections for Transaction Edit
- ✅ **In-Place Update**: Transaction edit now updates existing record without repositioning
- ✅ **Row Highlighting**: Edited row gets lime-green highlight for 4 seconds after save
- ✅ **Table Formatting**: Improved column widths, date formatting (29 Jul 2026 01:10 pm), right-aligned quantity with decimals
- ✅ **Context Preservation**: Filters, search, sort order, and scroll position preserved after editing
- ✅ **Optimistic Update**: Single transaction updated in state via `setTransactions(prev.map(...))` instead of full refetch

### July 30, 2026 - UI Consistency & Pagination
- ✅ **Action Column Consistency**: Transactions Action column now matches Products Master (right-aligned, consistent icon spacing with `mr-2`)
- ✅ **Pagination Component**: Created new `TablePagination.jsx` with page size selector (50/100/200) and full navigation (First, Prev, Page Numbers, Next, Last)
- ✅ **Tables Updated**: Added pagination to Transactions (72 items → 2 pages), Products, Vendors, and Inventory tables
- ✅ **Default Page Size**: 50 rows per page across all tables
- ✅ **State Preservation**: Page resets to 1 when search/sort changes; user state preserved after editing
- ✅ **Responsive**: Pagination controls hide First/Last on mobile, show page numbers dynamically

## Pending/Future Tasks (P1/P2)

### P2 - Dashboard Refactoring
- Break down Dashboard.js (2500+ lines) into smaller components
- Create separate files for each tab

### P2 - Automated Testing
- Create pytest files in /app/backend/tests
- Regression testing for inventory calculations

### P2 - Performance Optimization
- Server-side pagination for large datasets
- Lazy loading for reports

## Test Credentials
- **Admin**: pawandeep / Rasleen@123
- **Warehouses**: Main Warehouse, Galwali Gate, Chowk Frid, Dal Mandi

## Files of Reference
- `/app/frontend/src/components/Dashboard.js` - Main component
- `/app/frontend/src/components/InventoryReports.jsx` - Reports module
- `/app/frontend/src/components/InventoryStatements.jsx` - Statements module
- `/app/frontend/src/components/ArchiveManager.jsx` - Archive management
- `/app/frontend/src/components/TransactionEdit.jsx` - Transaction editing
- `/app/frontend/src/components/PrintChallan.js` - Multi-product challan
- `/app/backend/server.py` - All APIs
