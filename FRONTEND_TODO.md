# Frontend Implementation TODO

## Completed
✅ Login component with local and Google OAuth
✅ AuthCallback component for Google OAuth flow
✅ ProtectedRoute wrapper

## Still Needed

### 1. Update App.js Router
```javascript
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import Login from "./components/Login";
import AuthCallback from "./components/AuthCallback";
import ProtectedRoute from "./components/ProtectedRoute";
import Dashboard from "./components/Dashboard"; // Your existing App component

function AppRouter() {
  const location = useLocation();
  
  // Check for session_id in hash (Google OAuth callback)
  if (location.hash?.includes('session_id=')) {
    return <AuthCallback />;
  }
  
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/dashboard" element={
        <ProtectedRoute>
          <Dashboard />
        </ProtectedRoute>
      } />
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppRouter />
    </BrowserRouter>
  );
}
```

### 2. Update Dashboard Component (Current App.js)
- Add user context from Protected Route
- Add logout button in header
- Add role-based UI:
  - Hide "Add Product/Vendor" buttons for viewers
  - Hide "User Management" for non-admins
  - Show "Settings/Backup" only for admins

### 3. Create User Management Page (Admin Only)
**File**: `/app/frontend/src/components/UserManagement.js`

Features needed:
- List all users with roles
- Add new user (email, name, role, password)
- Edit user role
- Delete users (except self)
- Show user creation date

### 4. Create Backup Settings Page (Admin Only)
**File**: `/app/frontend/src/components/BackupSettings.js`

Features needed:
- Connect Google Sheets button
- Manual backup button
- Auto backup toggle
- Backup interval slider (hours)
- Last backup timestamp
- Link to Google Sheets

### 5. Add Navigation
Add new tabs or sidebar menu:
- Dashboard
- Master Data
- Transactions
- Inventory
- Reports
- User Management (admin only)
- Backup Settings (admin only)
- Logout button

### 6. API Integration Updates
Update all axios calls to include:
```javascript
withCredentials: true
```

Handle 401 errors globally and redirect to login.

### 7. Role-Based Rendering Helper
```javascript
const hasRole = (userRole, requiredRole) => {
  const hierarchy = { viewer: 0, manager: 1, admin: 2 };
  return hierarchy[userRole] >= hierarchy[requiredRole];
};
```

### 8. Test Flow
1. Navigate to app → redirects to /login
2. Login with admin credentials
3. Should see full access
4. Create viewer user
5. Logout and login as viewer
6. Should see limited access (no add/edit/delete buttons)

## Quick Implementation Priority

1. **High**: Update App.js routing and protect dashboard
2. **High**: Add logout button
3. **Medium**: User Management for admin
4. **Medium**: Backup Settings for admin  
5. **Low**: Role-based UI hiding

Would you like me to implement all of these now?
