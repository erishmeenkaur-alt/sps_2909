"""
Comprehensive Backend API Tests for SPS Groups Inventory Management System
Tests: Authentication, Warehouses, Users, Products, Vendors, Transactions, Inventory
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://inventory-pro-143.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "pawandeep"
ADMIN_PASSWORD = "Rasleen@123"
DEFAULT_WAREHOUSE = "Main Warehouse"


class TestAuthenticationFlow:
    """Test authentication endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def test_login_success_with_warehouse(self):
        """Test admin login with warehouse selection"""
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "user" in data
        assert "session_token" in data
        assert "warehouse" in data
        
        # Verify user data
        assert data["user"]["email"] == ADMIN_EMAIL
        assert data["user"]["role"] == "admin"
        assert data["warehouse"] == DEFAULT_WAREHOUSE
        
        print(f"Login successful - User: {data['user']['name']}, Role: {data['user']['role']}")
    
    def test_login_invalid_credentials(self):
        """Test login with wrong password"""
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": "wrongpassword",
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        assert response.status_code == 401
        assert "Invalid credentials" in response.json().get("detail", "")
    
    def test_get_user_warehouses(self):
        """Test fetching warehouses for admin user"""
        response = self.session.get(f"{BASE_URL}/api/auth/user-warehouses/{ADMIN_EMAIL}")
        assert response.status_code == 200
        warehouses = response.json()
        assert isinstance(warehouses, list)
        assert len(warehouses) > 0
        assert DEFAULT_WAREHOUSE in warehouses
        print(f"Admin warehouses: {warehouses}")
    
    def test_get_user_warehouses_nonexistent_user(self):
        """Test fetching warehouses for non-existent user"""
        response = self.session.get(f"{BASE_URL}/api/auth/user-warehouses/nonexistent@test.com")
        assert response.status_code == 404


class TestAuthenticatedEndpoints:
    """Test endpoints that require authentication"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login and get session token
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        assert response.status_code == 200, "Setup login failed"
        data = response.json()
        self.session_token = data["session_token"]
        self.session.cookies.set("session_token", self.session_token)
    
    def test_get_current_user(self):
        """Test /api/auth/me endpoint"""
        response = self.session.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == ADMIN_EMAIL
        assert data["role"] == "admin"
        assert "current_warehouse" in data
        print(f"Current user: {data['name']}, Warehouse: {data.get('current_warehouse')}")
    
    def test_logout(self):
        """Test logout functionality"""
        response = self.session.post(f"{BASE_URL}/api/auth/logout")
        assert response.status_code == 200
        assert "Logged out" in response.json().get("message", "")


class TestWarehouseManagement:
    """Test warehouse management endpoints (Admin only)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_all_warehouses(self):
        """Test fetching all warehouses"""
        response = self.session.get(f"{BASE_URL}/api/admin/warehouses")
        assert response.status_code == 200
        warehouses = response.json()
        assert isinstance(warehouses, list)
        print(f"Found {len(warehouses)} warehouses")
    
    def test_create_warehouse(self):
        """Test creating a new warehouse"""
        test_warehouse = {
            "warehouse_name": f"TEST_Warehouse_{uuid.uuid4().hex[:8]}",
            "location": "Test Location"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/admin/warehouses",
            json=test_warehouse
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["warehouse_name"] == test_warehouse["warehouse_name"]
        assert data["location"] == test_warehouse["location"]
        assert "id" in data
        
        # Cleanup - delete the test warehouse
        delete_response = self.session.delete(f"{BASE_URL}/api/admin/warehouses/{data['id']}")
        assert delete_response.status_code == 200
        print(f"Created and deleted test warehouse: {test_warehouse['warehouse_name']}")
    
    def test_create_duplicate_warehouse(self):
        """Test creating warehouse with duplicate name"""
        # First, get existing warehouses
        response = self.session.get(f"{BASE_URL}/api/admin/warehouses")
        warehouses = response.json()
        
        if warehouses:
            existing_name = warehouses[0]["warehouse_name"]
            response = self.session.post(
                f"{BASE_URL}/api/admin/warehouses",
                json={"warehouse_name": existing_name}
            )
            assert response.status_code == 400
            assert "already exists" in response.json().get("detail", "").lower()


class TestUserManagement:
    """Test user management endpoints (Admin only)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_all_users(self):
        """Test fetching all users"""
        response = self.session.get(f"{BASE_URL}/api/users")
        assert response.status_code == 200
        users = response.json()
        assert isinstance(users, list)
        assert len(users) > 0
        
        # Verify admin user exists
        admin_user = next((u for u in users if u["email"] == ADMIN_EMAIL), None)
        assert admin_user is not None
        assert admin_user["role"] == "admin"
        print(f"Found {len(users)} users")
    
    def test_create_user(self):
        """Test creating a new user"""
        test_user = {
            "email": f"TEST_user_{uuid.uuid4().hex[:8]}@test.com",
            "name": "Test User",
            "role": "viewer",
            "password": "TestPass123"
        }
        
        response = self.session.post(f"{BASE_URL}/api/users", json=test_user)
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == test_user["email"]
        assert data["name"] == test_user["name"]
        assert data["role"] == test_user["role"]
        assert "user_id" in data
        
        # Cleanup - delete the test user
        delete_response = self.session.delete(f"{BASE_URL}/api/users/{data['user_id']}")
        assert delete_response.status_code == 200
        print(f"Created and deleted test user: {test_user['email']}")
    
    def test_update_user(self):
        """Test updating a user"""
        # Create a test user first
        test_user = {
            "email": f"TEST_update_{uuid.uuid4().hex[:8]}@test.com",
            "name": "Original Name",
            "role": "viewer",
            "password": "TestPass123"
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/users", json=test_user)
        assert create_response.status_code == 200
        user_id = create_response.json()["user_id"]
        
        # Update the user
        update_data = {"name": "Updated Name", "role": "manager"}
        update_response = self.session.put(f"{BASE_URL}/api/users/{user_id}", json=update_data)
        assert update_response.status_code == 200
        
        updated_user = update_response.json()
        assert updated_user["name"] == "Updated Name"
        assert updated_user["role"] == "manager"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/users/{user_id}")
        print("User update test passed")


class TestProductManagement:
    """Test product CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_all_products(self):
        """Test fetching all products"""
        response = self.session.get(f"{BASE_URL}/api/products")
        assert response.status_code == 200
        products = response.json()
        assert isinstance(products, list)
        print(f"Found {len(products)} products")
    
    def test_create_product(self):
        """Test creating a new product"""
        test_product = {
            "product_name": f"TEST_Product_{uuid.uuid4().hex[:8]}",
            "category": "Millets",
            "warehouse": DEFAULT_WAREHOUSE
        }
        
        response = self.session.post(f"{BASE_URL}/api/products", json=test_product)
        assert response.status_code == 200
        data = response.json()
        
        assert data["product_name"] == test_product["product_name"]
        assert data["category"] == test_product["category"]
        assert "id" in data
        
        # Cleanup
        delete_response = self.session.delete(f"{BASE_URL}/api/products/{data['id']}")
        assert delete_response.status_code == 200
        print(f"Created and deleted test product: {test_product['product_name']}")
    
    def test_update_product(self):
        """Test updating a product"""
        # Create test product
        test_product = {
            "product_name": f"TEST_Update_{uuid.uuid4().hex[:8]}",
            "category": "Millets",
            "warehouse": DEFAULT_WAREHOUSE
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/products", json=test_product)
        product_id = create_response.json()["id"]
        
        # Update
        update_data = {"product_name": "Updated Product Name", "category": "Grains"}
        update_response = self.session.put(f"{BASE_URL}/api/products/{product_id}", json=update_data)
        assert update_response.status_code == 200
        
        updated = update_response.json()
        assert updated["product_name"] == "Updated Product Name"
        assert updated["category"] == "Grains"
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/products/{product_id}")


class TestVendorManagement:
    """Test vendor CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_all_vendors(self):
        """Test fetching all vendors"""
        response = self.session.get(f"{BASE_URL}/api/vendors")
        assert response.status_code == 200
        vendors = response.json()
        assert isinstance(vendors, list)
        print(f"Found {len(vendors)} vendors")
    
    def test_create_vendor(self):
        """Test creating a new vendor"""
        test_vendor = {
            "vendor_name": f"TEST_Vendor_{uuid.uuid4().hex[:8]}",
            "contact": "9876543210"
        }
        
        response = self.session.post(f"{BASE_URL}/api/vendors", json=test_vendor)
        assert response.status_code == 200
        data = response.json()
        
        assert data["vendor_name"] == test_vendor["vendor_name"]
        assert data["contact"] == test_vendor["contact"]
        
        # Cleanup
        delete_response = self.session.delete(f"{BASE_URL}/api/vendors/{data['id']}")
        assert delete_response.status_code == 200
        print(f"Created and deleted test vendor: {test_vendor['vendor_name']}")


class TestTransactionManagement:
    """Test transaction operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_all_transactions(self):
        """Test fetching all transactions"""
        response = self.session.get(f"{BASE_URL}/api/transactions")
        assert response.status_code == 200
        transactions = response.json()
        assert isinstance(transactions, list)
        print(f"Found {len(transactions)} transactions")
    
    def test_create_transaction_stock_in(self):
        """Test creating a stock IN transaction"""
        # First get existing products and vendors
        products = self.session.get(f"{BASE_URL}/api/products").json()
        vendors = self.session.get(f"{BASE_URL}/api/vendors").json()
        
        if not products or not vendors:
            pytest.skip("No products or vendors available for transaction test")
        
        transaction = {
            "product_id": products[0]["id"],
            "vendor_id": vendors[0]["id"],
            "transaction_type": "in",
            "quantity": 100.0,
            "notes": "TEST transaction"
        }
        
        response = self.session.post(f"{BASE_URL}/api/transactions", json=transaction)
        assert response.status_code == 200
        data = response.json()
        
        assert data["product_id"] == transaction["product_id"]
        assert data["transaction_type"] == "in"
        assert data["quantity"] == 100.0
        print(f"Created stock IN transaction: {data['id']}")
    
    def test_transaction_filtering(self):
        """Test transaction filtering by parameters"""
        # Get products first
        products = self.session.get(f"{BASE_URL}/api/products").json()
        
        if products:
            product_id = products[0]["id"]
            response = self.session.get(
                f"{BASE_URL}/api/transactions",
                params={"product_id": product_id}
            )
            assert response.status_code == 200
            transactions = response.json()
            
            # All returned transactions should be for this product
            for t in transactions:
                assert t["product_id"] == product_id


class TestInventoryEndpoints:
    """Test inventory calculation endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        data = response.json()
        self.session.cookies.set("session_token", data["session_token"])
    
    def test_get_inventory(self):
        """Test fetching inventory with calculated stock"""
        response = self.session.get(f"{BASE_URL}/api/inventory")
        assert response.status_code == 200
        inventory = response.json()
        assert isinstance(inventory, list)
        
        # Verify inventory structure
        if inventory:
            item = inventory[0]
            assert "product_name" in item
            assert "category" in item
            assert "in_stock" in item
            assert "out_stock" in item
            assert "current_stock" in item
            assert "low_stock_threshold" in item
            
            # Verify calculation
            assert item["current_stock"] == item["in_stock"] - item["out_stock"]
        
        print(f"Inventory has {len(inventory)} items")
    
    def test_get_inventory_by_warehouse(self):
        """Test filtering inventory by warehouse"""
        response = self.session.get(
            f"{BASE_URL}/api/inventory",
            params={"warehouse": DEFAULT_WAREHOUSE}
        )
        assert response.status_code == 200
        inventory = response.json()
        
        # All items should be from the specified warehouse
        for item in inventory:
            assert item.get("warehouse", DEFAULT_WAREHOUSE) == DEFAULT_WAREHOUSE
    
    def test_get_warehouses_list(self):
        """Test fetching warehouse list"""
        response = self.session.get(f"{BASE_URL}/api/warehouses")
        assert response.status_code == 200
        warehouses = response.json()
        assert isinstance(warehouses, list)


class TestRoleBasedAccess:
    """Test role-based access control"""
    
    def test_admin_can_access_user_management(self):
        """Test admin can access user management"""
        session = requests.Session()
        
        # Login as admin
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        session.cookies.set("session_token", response.json()["session_token"])
        
        # Access users endpoint
        response = session.get(f"{BASE_URL}/api/users")
        assert response.status_code == 200
    
    def test_admin_can_access_warehouse_management(self):
        """Test admin can access warehouse management"""
        session = requests.Session()
        
        # Login as admin
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_EMAIL,
                "password": ADMIN_PASSWORD,
                "warehouse": DEFAULT_WAREHOUSE
            }
        )
        session.cookies.set("session_token", response.json()["session_token"])
        
        # Access warehouses endpoint
        response = session.get(f"{BASE_URL}/api/admin/warehouses")
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
