# Remaining Frontend Updates

## ✅ Completed Backend Changes:
1. Added warehouse field to products
2. Changed low stock threshold to fixed 500 kg
3. Added warehouse filter to inventory and transactions endpoints
4. Added /api/warehouses endpoint
5. Updated CORS configuration
6. Logo downloaded to /app/frontend/public/logo.jpeg

## ✅ Completed Frontend Changes:
1. Login page updated with SPS GROUPS logo and company name

## 📋 Still Needed in Frontend:

### 1. Dashboard.js - Add Warehouse Support
- Add warehouse dropdown to Product form (Master Data tab)
- Update stats calculation to use 500kg threshold instead of 10%
- Update low stock alerts: `item.current_stock > 0 && item.current_stock < 500`

### 2. Dashboard.js - Hide Delete Buttons for Non-Admin
- Wrap all delete buttons with: `{currentUser?.role === 'admin' && ( ... )}`
- Locations:
  - Products table delete button
  - Vendors table delete button  
  - Transactions table delete button (already admin-only)

### 3. Reports Tab - Add Download Button
- Add download button similar to Inventory tab
- Export filtered transactions to Excel

### 4. Reports Tab - Add Warehouse Filter
- Add warehouse dropdown in filters section
- Fetch warehouses from `/api/warehouses`
- Update reportFilters state to include warehouse

### 5. Print Letterhead Feature
- Create PrintableStock component
- Include letterhead info:
  - Company: S.P SINGH AND SONS
  - Address: Regd Office: 1158, Kanak Mandi Near Golden Temple, Amritsar (Punjab) India 143001
  - Tel.: +91 9815269088, +91 9463564199
  - Email: spsinghandsons@gmail.com
  - Website: www.amanbrand.in
  - GSTIN: 03AOIPS7062J1ZN
- Add "Print" button in Inventory tab
- Use window.print() for printing

## Quick Implementation Guide:

### Warehouse in Product Form:
```javascript
const [warehouses, setWarehouses] = useState(['Main Warehouse']);

useEffect(() => {
  fetchWarehouses();
}, []);

const fetchWarehouses = async () => {
  try {
    const response = await axios.get(`${API}/warehouses`, { withCredentials: true });
    setWarehouses(response.data.length ? response.data : ['Main Warehouse']);
  } catch (error) {
    console.error("Error fetching warehouses:", error);
  }
};

// In product form, add:
<div className="space-y-2">
  <Label>Warehouse *</Label>
  <Input
    value={productForm.warehouse}
    onChange={(e) => setProductForm({ ...productForm, warehouse: e.target.value })}
    placeholder="e.g., Main Warehouse, Warehouse A"
    required
  />
</div>
```

### Fixed 500kg Threshold:
```javascript
// Update stats calculation:
lowStockItems: inventory.filter(item => item.current_stock > 0 && item.current_stock < 500),

// Update dashboard display:
<p className="text-xs text-stone-500 mt-2">Below 500 kg threshold</p>

// In inventory table status logic:
if (item.current_stock === 0) {
  status = "Out of Stock";
  statusColor = "bg-rose-100 text-rose-800 border-rose-200";
} else if (item.current_stock < 500) {
  status = "Low Stock";
  statusColor = "bg-amber-100 text-amber-800 border-amber-200";
}
```

### Hide Delete for Non-Admin:
```javascript
{currentUser?.role === 'admin' && (
  <Button
    onClick={() => handleDelete(item.id)}
    variant="ghost"
    size="sm"
    className="text-rose-600"
  >
    <Trash2 className="w-4 h-4" />
  </Button>
)}
```

Would you like me to implement all these changes now?
