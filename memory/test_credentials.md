# SPS Groups Inventory Management - Test Credentials

## Admin Account
- **Username**: pawandeep
- **Password**: Rasleen@123
- **Role**: admin (full access)

## Available Warehouses
1. **Main Warehouse** - Has 70 transactions, opening stock 100.50 kg, Total stock 64,797 kg
2. **Galwali Gate** - Empty warehouse (no transactions)
3. **Chowk Frid** - Additional warehouse
4. **Dal Mandi** - Additional warehouse

## Testing Notes
- Use Main Warehouse for testing with real data
- Use Galwali Gate for testing empty state
- Login form requires warehouse selection before sign-in
- Session cookies are used for authentication (withCredentials: true)

## API Testing
```bash
# Login
curl -X POST "https://challan-ready.preview.emergentagent.com/api/auth/login?email=pawandeep&password=Rasleen@123&warehouse=Main%20Warehouse" -H "Content-Type: application/json"

# Use session_token from response for subsequent requests
curl -X GET "https://challan-ready.preview.emergentagent.com/api/transactions" -H "Cookie: session_token=YOUR_TOKEN"
```
