# SPS GROUPS - Inventory Management System PRD

## Original Problem Statement
Build an inventory management system for SPS GROUPS with:
- Product entry with name, vendor, category (millets, flours, grains), in-stock quantity
- Inventory view with columns: Product Name, Category, Vendor, In Stock, Out Stock, Current Stock
- Excel export functionality (`stock_{current_date}.xlsx`)
- Dashboard with product status and low stock alerts
- Master lists for products and vendors (add/delete)
- Transactions tab for 'in' and 'out' stock movements with date/time
- Historical reports sortable by product, vendor, date
- All stock units in 'kg'
- Current stock cannot be negative (error on negative out-stock)
- Low stock alert threshold: 500 kg
- Multi-user auth with roles: Admin, Manager, Viewer
- Admin credentials: `pawandeep` / `Rasleen@123`
- Google Sheets backup (auto every 12 hours + manual)
- Multi-warehouse support with user-warehouse assignments
- Company branding: Logo + "SPS GROUPS" on login
- Print stock reports on letterhead

## Tech Stack
- **Backend**: FastAPI (Python) + MongoDB
- **Frontend**: React + Shadcn/UI + TailwindCSS
- **Authentication**: JWT sessions with cookies
- **Database**: MongoDB

## Core Features - Status

### ✅ COMPLETED
1. **Authentication System** (100%)
   - JWT-based login with session cookies
   - Multi-user support (Admin, Manager, Viewer roles)
   - Role-based access control (RBAC)
   - Warehouse selection at login
   - Google OAuth integration via Emergent Auth

2. **Dashboard** (100%)
   - Stats cards: Total Products, Total Stock, Low Stock Alerts, Out of Stock
   - Low stock alerts section (threshold: 500 kg)
   - Current warehouse context display

3. **Master Data** (100%)
   - Products CRUD (name, vendor, category, threshold)
   - Vendors CRUD (name, contact, phone)
   - Categories: Millets, Flours, Grains, Pulses

4. **Inventory Management** (100%)
   - Real-time inventory view by warehouse
   - In Stock, Out Stock, Current Stock calculations
   - Status badges: Normal, Low Stock, Out of Stock
   - Print Stock button
   - Download Excel button

5. **Transactions** (100%)
   - Stock In/Out transactions
   - Transaction history with date/time
   - Negative stock prevention

6. **Reports** (100%)
   - Filterable by date range, product, vendor
   - Transaction history view

7. **Multi-Warehouse** (100%)
   - Warehouse master data management (Admin only)
   - User-warehouse assignment
   - Warehouse-specific inventory filtering

8. **User Management** (100%)
   - Admin can create/edit/delete users
   - Role assignment (Admin, Manager, Viewer)
   - Warehouse access assignment

9. **UI/Branding** (100%)
   - Company logo on login page
   - "SPS GROUPS" branding
   - Professional design with Shadcn/UI

### 🔄 IN PROGRESS
None

### 📋 BACKLOG
1. **Print on Letterhead** (P1)
   - Current: Basic browser print
   - Needed: Use provided `LetterHead.docx` design

2. **Google Sheets Backup** (P1)
   - Backend code complete
   - Requires user to configure Google OAuth credentials
   - See `/app/GOOGLE_SHEETS_SETUP.md` for setup instructions

3. **Refactoring** (P2)
   - `Dashboard.js` is 1000+ lines - should be split into smaller components

## Key API Endpoints
- `POST /api/auth/login` - Login with warehouse
- `GET /api/auth/me` - Get current user
- `GET /api/auth/user-warehouses/{email}` - Get user's warehouses
- `GET/POST /api/warehouses` - Warehouse CRUD
- `GET/POST /api/users` - User management
- `GET/POST /api/products` - Product CRUD
- `GET/POST /api/vendors` - Vendor CRUD
- `GET/POST /api/transactions` - Transaction management
- `GET /api/inventory` - Current inventory status
- `GET /api/reports/transactions` - Filtered reports

## Database Collections
- `users` - User accounts
- `user_sessions` - Active sessions
- `user_warehouses` - User-warehouse assignments
- `warehouses` - Warehouse master data
- `products` - Product master data
- `vendors` - Vendor master data
- `transactions` - Stock movements

## Test Credentials
- **Admin**: `pawandeep` / `Rasleen@123`
- **Manager**: `spsinghandsons@gmail.com` (Google login)
- **Viewer**: `er.ishmeenkaur@gmail.com` (Google login)

## Files of Reference
- `/app/backend/server.py` - Main backend
- `/app/frontend/src/components/Dashboard.js` - Main UI
- `/app/frontend/src/components/Login.js` - Login page
- `/app/frontend/src/components/UserManagement.js` - User admin
- `/app/frontend/src/components/WarehouseManagement.js` - Warehouse admin
- `/app/frontend/src/components/PrintStock.js` - Print functionality

## Last Updated
January 17, 2026
