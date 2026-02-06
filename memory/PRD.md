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

### Phase 4 Features (P0 - Complete Feb 6, 2026)
1. **Data Migration** - Fixed historical transactions missing warehouse field (37 transactions migrated)
2. **Print Challan Enhancements** - Page size selector (A4, A3, POS) with single-page restriction
3. **User Enable/Disable** - Admin can enable/disable users with session invalidation
4. **Warehouse Enable/Disable** - Admin can enable/disable warehouses
5. **Category Deletion Constraint** - Cannot delete category if products are mapped
6. **Warehouse Deletion Constraint** - Cannot delete warehouse with transactions/batches/products
7. **Negative Inventory Prevention** - Blocks OUT transactions exceeding available stock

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
| Admin | Full access: Users, Warehouses, Categories, Reset, Audit Logs, Backup/Restore, Enable/Disable |
| Manager | Transactions, Products, Vendors, Manufacturing (create + edit), Reports |
| Viewer | Read-only: Dashboard, Inventory, Reports |

## Admin-Only Tabs
- Users Management (with enable/disable)
- Audit Logs (User Activity)
- Backup (Local + Google Sheets)

## Key API Endpoints

### Data Migration (New)
- `POST /api/admin/migrate-transaction-warehouses` - Fix historical transactions missing warehouse field

### Password Reset
- `POST /api/auth/forgot-password` - Send reset code to email
- `POST /api/auth/verify-reset-code` - Verify code and update password

### Audit Logs
- `GET /api/admin/audit-logs` - List logs with filters (user, action, resource_type, dates)
- `GET /api/admin/audit-logs/users` - Get unique users for filtering
- `DELETE /api/admin/audit-logs/cleanup` - Delete logs older than 30 days

### Local Backup
- `POST /api/admin/local-backup` - Create backup (optional notes)
- `GET /api/admin/local-backups` - List all backups
- `POST /api/admin/local-restore/{backup_id}?confirm=true` - Restore backup
- `DELETE /api/admin/local-backup/{backup_id}` - Delete backup

### User Management (New)
- `PATCH /api/users/{user_id}/status?is_active=true/false` - Enable/disable user

### Warehouse Management (New)
- `PATCH /api/admin/warehouses/{warehouse_id}/status?is_active=true/false` - Enable/disable warehouse

### Manufacturing
- `PUT /api/manufacturing/batch/{batch_id}` - Edit batch with inventory recalculation

## Data Models

### Audit Logs
```json
{
  "id": "string",
  "user_id": "string",
  "user_name": "string",
  "user_role": "string",
  "action": "login|logout|create|update|delete|restore|migrate",
  "resource_type": "session|product|transaction|manufacturing_batch|warehouse|backup|user",
  "resource_id": "string",
  "resource_name": "string",
  "details": "JSON string",
  "warehouse": "string",
  "timestamp": "datetime"
}
```

### Password Reset Tokens
```json
{
  "id": "string",
  "email": "string",
  "code": "6-digit string",
  "expires_at": "datetime (15 min)",
  "used": "boolean",
  "created_at": "datetime"
}
```

### Local Backups
```json
{
  "id": "string",
  "filename": "backup_YYYYMMDD_HHMMSS.json",
  "file_path": "string",
  "file_size": "integer (bytes)",
  "backup_type": "manual|scheduled",
  "collections_backed_up": ["users", "products", "transactions", ...],
  "record_counts": {"users": 10, "products": 50, ...},
  "created_by": "string",
  "created_at": "datetime",
  "notes": "string (optional)"
}
```

## What's Been Implemented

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
- [ ] Refactor Dashboard.js monolith (~1700+ lines) into smaller components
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
- `/app/test_reports/iteration_7.json` - Latest comprehensive test (100% pass rate)

## Last Updated
February 6, 2026
