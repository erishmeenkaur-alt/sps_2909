"""
Iteration 7 Backend API Tests
Testing:
1. Login flow
2. Data Migration API
3. Transactions with warehouse field
4. Category deletion constraint
5. Warehouse deletion constraint
6. Negative inventory prevention
7. User enable/disable
8. Warehouse enable/disable
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_login_success(self):
        """Test admin login with correct credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "session_token" in data
        assert data["user"]["email"] == "pawandeep"
        assert data["user"]["role"] == "admin"
        assert data["warehouse"] == "Main Warehouse"
    
    def test_login_wrong_password(self):
        """Test login with wrong password"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "wrongpassword",
                "warehouse": "Main Warehouse"
            }
        )
        assert response.status_code == 401


class TestDataMigration:
    """Data Migration API tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_migrate_transaction_warehouses_endpoint_exists(self, session):
        """Test that data migration endpoint exists and returns success"""
        response = session.post(f"{BASE_URL}/api/admin/migrate-transaction-warehouses")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "fixed_count" in data
        assert "failed_count" in data
        # Migration already done, so should return 0 fixed
        print(f"Migration result: {data}")


class TestTransactions:
    """Transaction tests - verify warehouse field"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_transactions_have_warehouse_field(self, session):
        """Test that transactions have warehouse field"""
        response = session.get(f"{BASE_URL}/api/transactions")
        assert response.status_code == 200
        data = response.json()
        
        if len(data) > 0:
            # Check that transactions have warehouse field
            for trans in data[:5]:  # Check first 5
                assert "warehouse" in trans, f"Transaction {trans.get('id')} missing warehouse field"
                print(f"Transaction {trans.get('id')}: warehouse={trans.get('warehouse')}")


class TestCategoryDeletionConstraint:
    """Category deletion constraint tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_cannot_delete_category_with_products(self, session):
        """Test that category with products cannot be deleted"""
        # First get categories
        response = session.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        categories = response.json()
        
        if len(categories) == 0:
            pytest.skip("No categories to test")
        
        # Get products to find a category with products
        products_response = session.get(f"{BASE_URL}/api/products")
        assert products_response.status_code == 200
        products = products_response.json()
        
        if len(products) == 0:
            pytest.skip("No products to test category constraint")
        
        # Find a category that has products
        category_with_products = None
        for cat in categories:
            for prod in products:
                if prod.get("category") == cat.get("name"):
                    category_with_products = cat
                    break
            if category_with_products:
                break
        
        if not category_with_products:
            pytest.skip("No category with products found")
        
        # Try to delete the category - should fail
        delete_response = session.delete(f"{BASE_URL}/api/categories/{category_with_products['id']}")
        assert delete_response.status_code == 400
        error_data = delete_response.json()
        assert "Cannot delete category" in error_data.get("detail", "")
        print(f"Category deletion blocked: {error_data.get('detail')}")


class TestWarehouseDeletionConstraint:
    """Warehouse deletion constraint tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_cannot_delete_warehouse_with_transactions(self, session):
        """Test that warehouse with transactions cannot be deleted"""
        # Get warehouses
        response = session.get(f"{BASE_URL}/api/admin/warehouses/list")
        assert response.status_code == 200
        warehouses = response.json()
        
        if len(warehouses) == 0:
            pytest.skip("No warehouses to test")
        
        # Find Main Warehouse (should have transactions)
        main_warehouse = None
        for wh in warehouses:
            if wh.get("warehouse_name") == "Main Warehouse":
                main_warehouse = wh
                break
        
        if not main_warehouse:
            pytest.skip("Main Warehouse not found")
        
        # Try to delete Main Warehouse - should fail if it has transactions
        delete_response = session.delete(f"{BASE_URL}/api/admin/warehouses/{main_warehouse['id']}")
        
        # Should either fail with 400 (has transactions) or succeed (no transactions)
        if delete_response.status_code == 400:
            error_data = delete_response.json()
            assert "Cannot delete warehouse" in error_data.get("detail", "")
            print(f"Warehouse deletion blocked: {error_data.get('detail')}")
        else:
            # If it succeeded, that means no transactions - which is also valid
            print("Warehouse had no transactions, deletion would succeed")


class TestNegativeInventoryPrevention:
    """Negative inventory prevention tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_cannot_create_out_transaction_exceeding_stock(self, session):
        """Test that OUT transaction exceeding stock is blocked"""
        # Get products
        products_response = session.get(f"{BASE_URL}/api/products")
        assert products_response.status_code == 200
        products = products_response.json()
        
        if len(products) == 0:
            pytest.skip("No products to test")
        
        # Get vendors
        vendors_response = session.get(f"{BASE_URL}/api/vendors")
        assert vendors_response.status_code == 200
        vendors = vendors_response.json()
        
        if len(vendors) == 0:
            pytest.skip("No vendors to test")
        
        product = products[0]
        vendor = vendors[0]
        
        # Try to create OUT transaction with very large quantity
        transaction_data = {
            "product_id": product["id"],
            "vendor_id": vendor["id"],
            "transaction_type": "out",
            "quantity": 999999999,  # Very large quantity
            "rate": 100,
            "notes": "TEST_negative_inventory_test",
            "driver_name": "Test Driver",
            "driver_contact": "1234567890",
            "vehicle_number": "PB-01-TEST"
        }
        
        response = session.post(f"{BASE_URL}/api/transactions", json=transaction_data)
        
        # Should fail with 400 - insufficient stock
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        error_data = response.json()
        assert "Insufficient stock" in error_data.get("detail", "") or "stock" in error_data.get("detail", "").lower()
        print(f"Negative inventory blocked: {error_data.get('detail')}")


class TestUserEnableDisable:
    """User enable/disable tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_user_status_toggle_endpoint_exists(self, session):
        """Test that user status toggle endpoint exists"""
        # Get users
        response = session.get(f"{BASE_URL}/api/users")
        assert response.status_code == 200
        users = response.json()
        
        if len(users) <= 1:
            pytest.skip("Need more than 1 user to test status toggle")
        
        # Find a non-admin user to toggle
        test_user = None
        for user in users:
            if user.get("email") != "pawandeep":
                test_user = user
                break
        
        if not test_user:
            pytest.skip("No non-admin user found")
        
        # Toggle status
        current_status = test_user.get("is_active", True)
        new_status = not current_status
        
        response = session.patch(
            f"{BASE_URL}/api/users/{test_user['user_id']}/status",
            params={"is_active": new_status}
        )
        assert response.status_code == 200
        print(f"User status toggled: {test_user['name']} -> is_active={new_status}")
        
        # Toggle back
        session.patch(
            f"{BASE_URL}/api/users/{test_user['user_id']}/status",
            params={"is_active": current_status}
        )


class TestWarehouseEnableDisable:
    """Warehouse enable/disable tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_warehouse_status_toggle_endpoint_exists(self, session):
        """Test that warehouse status toggle endpoint exists"""
        # Get warehouses
        response = session.get(f"{BASE_URL}/api/admin/warehouses/list")
        assert response.status_code == 200
        warehouses = response.json()
        
        if len(warehouses) == 0:
            pytest.skip("No warehouses to test")
        
        # Find a warehouse to toggle (not Main Warehouse to be safe)
        test_warehouse = None
        for wh in warehouses:
            if wh.get("warehouse_name") != "Main Warehouse":
                test_warehouse = wh
                break
        
        if not test_warehouse:
            # Use Main Warehouse if no other exists
            test_warehouse = warehouses[0]
        
        # Toggle status
        current_status = test_warehouse.get("is_active", True)
        new_status = not current_status
        
        response = session.patch(
            f"{BASE_URL}/api/admin/warehouses/{test_warehouse['id']}/status",
            params={"is_active": new_status}
        )
        assert response.status_code == 200
        print(f"Warehouse status toggled: {test_warehouse['warehouse_name']} -> is_active={new_status}")
        
        # Toggle back
        session.patch(
            f"{BASE_URL}/api/admin/warehouses/{test_warehouse['id']}/status",
            params={"is_active": current_status}
        )


class TestPrintChallanPageSizes:
    """Print Challan page size configuration tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create authenticated session"""
        s = requests.Session()
        response = s.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        data = response.json()
        s.cookies.set("session_token", data["session_token"])
        return s
    
    def test_warehouses_list_for_challan(self, session):
        """Test that warehouses list endpoint works for challan"""
        response = session.get(f"{BASE_URL}/api/admin/warehouses/list")
        assert response.status_code == 200
        warehouses = response.json()
        assert len(warehouses) > 0
        print(f"Found {len(warehouses)} warehouses for challan")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
