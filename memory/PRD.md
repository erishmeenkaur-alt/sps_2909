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

### Phase 2 Features (P0 - Complete Jan 21, 2026)
1. **Admin Warehouse Reset** - Secure password-protected transaction reset
2. **Enhanced Logistics Tracking** - Driver Name, Contact Number, Vehicle Number (mandatory)
3. **Multilingual Support** - English, Hindi (हिंदी), Punjabi (ਪੰਜਾਬੀ)
4. **Product Category Master** - Admin-only category management
5. **Manufacturing Module** - Raw material to finished goods conversion with process loss

### Phase 3 Features (P0 - Complete Jan 21, 2026)
1. **Forgot Password via Email** - Password reset with 6-digit code (15 min expiry)
2. **User Activity Logs (Audit Trail)** - Login/logout, edits, all actions with 30-day retention
3. **Local Backup & Restore** - MongoDB backup to local server storage
4. **Manufacturing Edit** - Edit any batch with automatic inventory recalculation
5. **Challan Printing Fix** - Proper pagination with header/footer repeat
6. **Manufacturing DateTime** - Both date AND time tracked for batches

### Phase 4 Features (P0 - Complete Feb 11, 2026)
1. **Data Migration** - Fixed historical transactions missing warehouse field (37 transactions migrated)
2. **Print Challan Enhancements** - Page size selector (A4, A3, POS) with single-page restriction
3. **User Enable/Disable** - Admin can enable/disable users with session invalidation
4. **Warehouse Enable/Disable** - Admin can enable/disable warehouses
5. **Category Deletion Constraint** - Cannot delete category if products are mapped
6. **Warehouse Deletion Constraint** - Cannot delete warehouse with transactions/batches/products
7. **Negative Inventory Prevention** - Blocks OUT transactions exceeding available stock

### Phase 5 Features (P0 - Complete Feb 11, 2026)
1. **Manufacturing Edit Fix** - Edit now UPDATES existing batch instead of creating new one
   - Frontend uses PUT instead of POST when editingBatch is set
   - Sheet title changes to "Edit Manufacturing Batch" when editing
   - Button text changes to "Update Batch" when editing
2. **Challan Save Workflow** - Print by default, optional save
   - Challans are NOT auto-saved on generation
   - "Save Challan" button to explicitly save to database
   - Duplicate save prevention based on transaction IDs
3. **View Saved Challans** - New feature to view and manage saved challans
   - Accessible via "View Saved Challans" button in Transactions tab
   - Filters: Challan Number, Party Name, Date Range
   - Actions: View, Print, Delete (admin only)
   - Pagination support

## Tech Stack
- **Frontend**: React + Shadcn/UI + TailwindCSS
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT with session cookies
- **Email**: Resend API (for password reset)
- **Integrations**: Google Sheets API (cloud backup), Google Auth

## User Roles
| Role | Permissions |
|------|-------------|
| Admin | Full access: Users, Warehouses, Categories, Reset, Audit Logs, Backup/Restore, Enable/Disable, Delete Challans |
| Manager | Transactions, Products, Vendors, Manufacturing (create + edit), Reports, Save/View Challans |
| Viewer | Read-only: Dashboard, Inventory, Reports, View Challans |

## Admin-Only Tabs
- Users Management (with enable/disable)
- Audit Logs (User Activity)
- Backup (Local + Google Sheets)

## Key API Endpoints

### Challan Management (New - Phase 5)
- `POST /api/challans/save` - Save a challan to database
- `GET /api/challans` - List saved challans with filters (party_name, challan_number, date range)
- `GET /api/challans/{challan_id}` - Get single challan details
- `DELETE /api/challans/{challan_id}` - Delete challan (admin only)
- `GET /api/challans/check-saved?transaction_ids=...` - Check if challan exists for given transactions

### Manufacturing
- `POST /api/manufacturing/batch` - Create new manufacturing batch
- `PUT /api/manufacturing/batch/{batch_id}` - Update existing batch (preserves batch_id)
- `GET /api/manufacturing/batches` - List all batches

### Data Migration
- `POST /api/admin/migrate-transaction-warehouses` - Fix historical transactions missing warehouse field

### Password Reset
- `POST /api/auth/forgot-password` - Send reset code to email
- `POST /api/auth/verify-reset-code` - Verify code and update password

## Data Models

### Challan (New - Phase 5)
```json
{
  "id": "string",
  "challan_number": "CH-YYYYMMDD-XXXX",
  "from_warehouse": "string",
  "from_location": "string",
  "to_name": "string",
  "to_address": "string",
  "to_phone": "string",
  "to_gst": "string",
  "vehicle_number": "string",
  "driver_name": "string",
  "driver_phone": "string",
  "items": [{"product_id", "product_name", "category", "quantity", "transaction_id"}],
  "total_quantity": "float",
  "challan_date": "datetime",
  "transaction_ids": ["string"],
  "page_size": "A4|A3|POS",
  "status": "saved",
  "notes": "string",
  "created_by": "string",
  "warehouse": "string",
  "created_at": "datetime"
}
```

### Audit Logs
```json
{
  "id": "string",
  "user_id": "string",
  "user_name": "string",
  "user_role": "string",
  "action": "login|logout|create|update|delete|restore|migrate",
  "resource_type": "session|product|transaction|manufacturing_batch|warehouse|backup|user|challan",
  "resource_id": "string",
  "resource_name": "string",
  "details": "JSON string",
  "warehouse": "string",
  "timestamp": "datetime"
}
```

## What's Been Implemented

### February 11, 2026 (Session 5 - Iteration 8)
- ✅ **Manufacturing Edit Fix** - Now uses PUT to update existing batch instead of creating new
- ✅ **Challan Save Workflow** - Print by default, explicit Save Challan button
- ✅ **View Saved Challans** - New modal with filters and pagination
- ✅ **Duplicate Challan Prevention** - Cannot save same challan twice for same transactions

### February 6, 2026 (Session 4 - Iteration 7)
- ✅ **Data Migration** - Fixed 37 historical transactions missing warehouse field
- ✅ **Print Challan Page Sizes** - A4 (max 15), A3 (max 25), POS (max 8) with single-page restriction
- ✅ **User Enable/Disable** - Toggle with Power/PowerOff icons, session invalidation
- ✅ **Warehouse Enable/Disable** - Toggle in Warehouse Master
- ✅ **Category Deletion Constraint** - Blocks deletion if products mapped
- ✅ **Warehouse Deletion Constraint** - Blocks deletion if transactions/batches/products exist
- ✅ **Negative Inventory Prevention** - Already implemented, verified working

### January 21, 2026 (Session 2)
- ✅ **Forgot Password** - Email-based reset with 6-digit code (Resend API)
- ✅ **Audit Logs** - Full audit trail with filters and 30-day retention
- ✅ **Local Backup & Restore** - Create, list, restore backups to local server
- ✅ **Manufacturing Edit** - Edit any batch with automatic inventory recalculation
- ✅ **Challan Pagination** - Fixed header/footer repeat for multi-page printing
- ✅ **Manufacturing DateTime** - Shows both date AND time for batches

### January 21, 2026 (Session 1)
- ✅ Warehouse Reset Feature
- ✅ Logistics Tracking fields
- ✅ Multilingual Support (EN/HI/PA)
- ✅ Category Master
- ✅ Manufacturing Module
- ✅ Dashboard Language Selector

### Previous Sessions
- ✅ Multi-warehouse management refactor
- ✅ Challan printing with multi-transaction support
- ✅ Opening stock feature
- ✅ Deployment readiness
- ✅ Pagination for performance

## Environment Variables Required

### Backend (.env)
- `MONGO_URL` - MongoDB connection string
- `DB_NAME` - Database name
- `DEFAULT_ADMIN_USERNAME` - Admin username
- `DEFAULT_ADMIN_PASSWORD` - Admin password
- `RESEND_API_KEY` - (Optional) For password reset emails
- `SENDER_EMAIL` - (Optional) Email sender address

## Prioritized Backlog

### P1 (Nice to Have)
- [ ] Refactor Dashboard.js monolith (~1800+ lines) into smaller components
- [ ] Add more dashboard analytics/charts
- [ ] Batch import/export for products
- [ ] Manufacturing reports filter
- [ ] Automated pytest tests for business rules

### P2 (Future)
- [ ] Mobile responsive optimization
- [ ] Push notifications for low stock
- [ ] Role-based access control refinement

## Test Credentials
- **Admin**: pawandeep / Rasleen@123
- **Default Warehouse**: Main Warehouse

## Warehouses
- Main Warehouse (Amritsar, Punjab)
- Dal Mandi (1158 Kanak Mandi)
- Galwali Gate (21 amritsar)
- Chowk Frid (Amritsar)

## MOCKED Features
- **Email sending** - Resend API key not configured, forgot password flow works but emails not actually sent

## Test Reports
- `/app/test_reports/iteration_8.json` - Latest comprehensive test (100% pass rate)

## New Files Created
- `/app/frontend/src/components/SavedChallans.js` - Component for viewing saved challans

## Last Updated
February 11, 2026
