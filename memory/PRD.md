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

## Recent Changes (Jan 19, 2026)

### Delivery Challan Feature (NEW)
- **Challan print option for Out-Stock items** in Transactions tab
- "Challan" button visible for all Out-stock transactions
- Input form for: Receiver Name, Phone, Delivery Address, Vehicle Number, Driver Name
- Professional challan with letterhead design
- Includes: Challan No, Date, Warehouse, Receiver/Transport details, Item table, Signatures

### Warehouse Management Updates
- **Removed separate Warehouses tab** - Warehouse management moved into Master Data as sub-tab
- **Warehouse filtering by session** - Admin/User sees only data for their selected warehouse at login
- **Product creation simplified** - No warehouse field in product form (auto-assigned to login warehouse)
- **Role-based Warehouse access** - Only admin can see "Warehouses Master" sub-tab in Master Data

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
   - Data filtered by login warehouse

3. **Master Data** (100%)
   - Products CRUD (name, category) - warehouse auto-assigned
   - Vendors CRUD (name, contact, phone)
   - **Warehouses CRUD (Admin only)** - moved to sub-tab
   - Categories: Millets, Flours, Grains, Pulses

4. **Inventory Management** (100%)
   - Real-time inventory view filtered by login warehouse
   - In Stock, Out Stock, Current Stock calculations
   - Status badges: Normal, Low Stock, Out of Stock
   - Print Stock button
   - Download Excel button

5. **Transactions** (100%)
   - Stock In/Out transactions
   - Transaction history filtered by warehouse
   - Negative stock prevention

6. **Reports** (100%)
   - Filterable by date range, product, vendor
   - Transaction history filtered by warehouse

7. **Multi-Warehouse** (100%)
   - Warehouse master data management (Admin only - inside Master Data)
   - User-warehouse assignment
   - Warehouse-specific data filtering at login
   - No cross-warehouse data visibility

8. **User Management** (100%)
   - Admin can create/edit/delete users
   - Role assignment (Admin, Manager, Viewer)
   - Warehouse access assignment

9. **UI/Branding** (100%)
   - Company logo on login page
   - "SPS GROUPS" branding
   - Professional design with Shadcn/UI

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
- `POST /api/admin/warehouses` - Create warehouse (Admin)
- `GET/POST /api/users` - User management
- `GET/POST /api/products` - Product CRUD (filtered by session warehouse)
- `GET/POST /api/vendors` - Vendor CRUD
- `GET/POST /api/transactions` - Transaction management (filtered by warehouse)
- `GET /api/inventory` - Current inventory status (filtered by warehouse)

## Database Collections
- `users` - User accounts
- `user_sessions` - Active sessions with current_warehouse
- `user_warehouses` - User-warehouse assignments
- `warehouses` - Warehouse master data
- `products` - Product master data (with warehouse field)
- `vendors` - Vendor master data
- `transactions` - Stock movements

## Test Credentials
- **Admin**: `pawandeep` / `Rasleen@123`
- **Manager**: `spsinghandsons@gmail.com` (Google login)
- **Viewer**: `er.ishmeenkaur@gmail.com` (Google login)

## Warehouses
- Main Warehouse (Amritsar, Punjab)
- Dal Mandi (1158 Kanak Mandi)
- Galwali Gate (21 amritsar)

## Last Updated
January 19, 2026
