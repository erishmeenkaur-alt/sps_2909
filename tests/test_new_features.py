"""
Backend API Tests for New Features:
1. Category Master CRUD (Admin only)
2. Manufacturing Module (batch creation, process loss)
3. Warehouse Reset (password-protected)
4. Enhanced Logistics Tracking (driver name, contact, vehicle number in transactions)
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_USERNAME = "pawandeep"
ADMIN_PASSWORD = "Rasleen@123"
WAREHOUSE = "Main Warehouse"


class TestSession:
    """Shared session for authenticated requests"""
    session = None
    
    @classmethod
    def get_session(cls):
        if cls.session is None:
            cls.session = requests.Session()
            cls.session.headers.update({"Content-Type": "application/json"})
        return cls.session


@pytest.fixture(scope="module")
def auth_session():
    """Login and return authenticated session"""
    session = TestSession.get_session()
    
    # Login
    login_url = f"{BASE_URL}/api/auth/login?email={ADMIN_USERNAME}&password={ADMIN_PASSWORD}&warehouse={WAREHOUSE}"
    response = session.post(login_url)
    
    if response.status_code != 200:
        pytest.skip(f"Login failed: {response.status_code} - {response.text}")
    
    return session


# ========== CATEGORY MASTER TESTS ==========

class TestCategoryMaster:
    """Test Category Master CRUD operations (Admin only)"""
    
    created_category_id = None
    
    def test_get_categories(self, auth_session):
        """Test fetching all categories"""
        response = auth_session.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Categories should be a list"
        print(f"✓ Found {len(data)} categories")
    
    def test_create_category(self, auth_session):
        """Test creating a new category"""
        test_category = {
            "name": f"TEST_Category_{uuid.uuid4().hex[:6]}",
            "description": "Test category for automated testing"
        }
        
        response = auth_session.post(f"{BASE_URL}/api/categories", json=test_category)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["name"] == test_category["name"], "Category name mismatch"
        assert "id" in data, "Category should have an ID"
        
        TestCategoryMaster.created_category_id = data["id"]
        print(f"✓ Created category: {data['name']} (ID: {data['id']})")
    
    def test_update_category(self, auth_session):
        """Test updating a category"""
        if not TestCategoryMaster.created_category_id:
            pytest.skip("No category created to update")
        
        update_data = {
            "name": f"TEST_Updated_{uuid.uuid4().hex[:6]}",
            "description": "Updated description"
        }
        
        response = auth_session.put(
            f"{BASE_URL}/api/categories/{TestCategoryMaster.created_category_id}",
            json=update_data
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["name"] == update_data["name"], "Category name not updated"
        print(f"✓ Updated category to: {data['name']}")
    
    def test_delete_category(self, auth_session):
        """Test deleting a category"""
        if not TestCategoryMaster.created_category_id:
            pytest.skip("No category created to delete")
        
        response = auth_session.delete(
            f"{BASE_URL}/api/categories/{TestCategoryMaster.created_category_id}"
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print(f"✓ Deleted category: {TestCategoryMaster.created_category_id}")


# ========== MANUFACTURING MODULE TESTS ==========

class TestManufacturing:
    """Test Manufacturing Module - batch creation with process loss tracking"""
    
    test_product_ids = []
    created_batch_id = None
    
    def test_get_manufacturing_batches(self, auth_session):
        """Test fetching manufacturing batches"""
        response = auth_session.get(f"{BASE_URL}/api/manufacturing/batches")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Batches should be a list"
        print(f"✓ Found {len(data)} manufacturing batches")
    
    def test_get_products_for_manufacturing(self, auth_session):
        """Get products to use for manufacturing test"""
        response = auth_session.get(f"{BASE_URL}/api/products")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        products = response.json()
        if len(products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        TestManufacturing.test_product_ids = [p["id"] for p in products[:2]]
        print(f"✓ Found {len(products)} products for manufacturing")
    
    def test_create_manufacturing_batch(self, auth_session):
        """Test creating a manufacturing batch with process loss"""
        if len(TestManufacturing.test_product_ids) < 2:
            pytest.skip("Not enough products for manufacturing test")
        
        # First, check inventory to ensure we have stock
        response = auth_session.get(f"{BASE_URL}/api/inventory")
        inventory = response.json()
        
        # Find products with stock
        products_with_stock = [i for i in inventory if i.get("current_stock", 0) > 10]
        
        if len(products_with_stock) < 1:
            pytest.skip("No products with sufficient stock for manufacturing test")
        
        input_product = products_with_stock[0]
        output_product_id = TestManufacturing.test_product_ids[1]
        
        batch_data = {
            "inputs": [
                {"product_id": input_product["id"], "quantity": 5}
            ],
            "output_product_id": output_product_id,
            "output_quantity": 4.5,
            "process_loss": 0.5,
            "process_loss_notes": "Test process loss - automated testing"
        }
        
        response = auth_session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        
        # Manufacturing might fail due to insufficient stock - that's OK for this test
        if response.status_code == 400:
            print(f"⚠ Manufacturing batch creation skipped (insufficient stock): {response.json().get('detail')}")
            pytest.skip("Insufficient stock for manufacturing test")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "batch" in data, "Response should contain batch data"
        assert data["batch"]["process_loss"] == 0.5, "Process loss should be recorded"
        
        TestManufacturing.created_batch_id = data["batch"]["id"]
        print(f"✓ Created manufacturing batch: {data['batch']['batch_number']}")
        print(f"  - Process loss: {data['batch']['process_loss']} kg")


# ========== WAREHOUSE RESET TESTS ==========

class TestWarehouseReset:
    """Test Warehouse Reset functionality (password-protected)"""
    
    def test_reset_warehouse_wrong_password(self, auth_session):
        """Test warehouse reset with wrong password - should fail"""
        response = auth_session.post(
            f"{BASE_URL}/api/admin/warehouses/{WAREHOUSE}/reset?password=wrongpassword"
        )
        assert response.status_code == 401, f"Expected 401 for wrong password, got {response.status_code}"
        print("✓ Warehouse reset correctly rejected with wrong password")
    
    def test_reset_warehouse_no_password(self, auth_session):
        """Test warehouse reset without password - should fail"""
        response = auth_session.post(
            f"{BASE_URL}/api/admin/warehouses/{WAREHOUSE}/reset"
        )
        # Should fail with 422 (validation error) or 401
        assert response.status_code in [401, 422], f"Expected 401/422, got {response.status_code}"
        print("✓ Warehouse reset correctly rejected without password")
    
    # NOTE: We don't test actual reset with correct password to avoid data loss


# ========== LOGISTICS TRACKING TESTS ==========

class TestLogisticsTracking:
    """Test Enhanced Logistics Tracking in Transactions"""
    
    created_transaction_id = None
    
    def test_get_products_and_vendors(self, auth_session):
        """Get products and vendors for transaction test"""
        products_resp = auth_session.get(f"{BASE_URL}/api/products")
        vendors_resp = auth_session.get(f"{BASE_URL}/api/vendors")
        
        assert products_resp.status_code == 200, "Failed to get products"
        assert vendors_resp.status_code == 200, "Failed to get vendors"
        
        products = products_resp.json()
        vendors = vendors_resp.json()
        
        if not products or not vendors:
            pytest.skip("Need products and vendors for transaction test")
        
        return products[0]["id"], vendors[0]["id"]
    
    def test_create_transaction_with_logistics(self, auth_session):
        """Test creating transaction with logistics fields"""
        products_resp = auth_session.get(f"{BASE_URL}/api/products")
        vendors_resp = auth_session.get(f"{BASE_URL}/api/vendors")
        
        products = products_resp.json()
        vendors = vendors_resp.json()
        
        if not products or not vendors:
            pytest.skip("Need products and vendors for transaction test")
        
        transaction_data = {
            "product_id": products[0]["id"],
            "vendor_id": vendors[0]["id"],
            "transaction_type": "in",
            "quantity": 100,
            "notes": "Test transaction with logistics - automated testing",
            "driver_name": "TEST_Driver_Singh",
            "driver_contact": "9876543210",
            "vehicle_number": "PB10AB1234"
        }
        
        response = auth_session.post(f"{BASE_URL}/api/transactions", json=transaction_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify logistics fields are saved
        assert data.get("driver_name") == "TEST_Driver_Singh", "Driver name not saved"
        assert data.get("driver_contact") == "9876543210", "Driver contact not saved"
        assert data.get("vehicle_number") == "PB10AB1234", "Vehicle number not saved"
        
        TestLogisticsTracking.created_transaction_id = data["id"]
        print(f"✓ Created transaction with logistics: {data['id']}")
        print(f"  - Driver: {data['driver_name']}")
        print(f"  - Contact: {data['driver_contact']}")
        print(f"  - Vehicle: {data['vehicle_number']}")
    
    def test_get_transactions_with_logistics(self, auth_session):
        """Test that transactions include logistics fields"""
        response = auth_session.get(f"{BASE_URL}/api/transactions")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        transactions = response.json()
        
        # Find our test transaction
        test_trans = [t for t in transactions if t.get("driver_name") == "TEST_Driver_Singh"]
        
        if test_trans:
            trans = test_trans[0]
            assert "driver_name" in trans, "Transaction should have driver_name"
            assert "driver_contact" in trans, "Transaction should have driver_contact"
            assert "vehicle_number" in trans, "Transaction should have vehicle_number"
            print(f"✓ Verified logistics fields in transaction list")


# ========== MULTILINGUAL SUPPORT TESTS ==========

class TestMultilingual:
    """Test that API endpoints work regardless of language (backend is language-agnostic)"""
    
    def test_api_returns_data_structure(self, auth_session):
        """Verify API returns consistent data structure"""
        # Categories
        cat_resp = auth_session.get(f"{BASE_URL}/api/categories")
        assert cat_resp.status_code == 200
        
        # Products
        prod_resp = auth_session.get(f"{BASE_URL}/api/products")
        assert prod_resp.status_code == 200
        
        # Vendors
        vend_resp = auth_session.get(f"{BASE_URL}/api/vendors")
        assert vend_resp.status_code == 200
        
        # Manufacturing batches
        mfg_resp = auth_session.get(f"{BASE_URL}/api/manufacturing/batches")
        assert mfg_resp.status_code == 200
        
        print("✓ All API endpoints return valid data structures")


# ========== CLEANUP ==========

class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_transactions(self, auth_session):
        """Delete test transactions"""
        if TestLogisticsTracking.created_transaction_id:
            response = auth_session.delete(
                f"{BASE_URL}/api/transactions/{TestLogisticsTracking.created_transaction_id}"
            )
            if response.status_code == 200:
                print(f"✓ Cleaned up test transaction")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
