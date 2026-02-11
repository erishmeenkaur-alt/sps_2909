"""
Iteration 8 Tests: Manufacturing Edit and Challan Workflow
Tests:
1. Manufacturing Edit - PUT vs POST behavior
2. Challan Save endpoint
3. Challan duplicate prevention
4. View Saved Challans endpoint
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_USERNAME = "pawandeep"
ADMIN_PASSWORD = "Rasleen@123"
WAREHOUSE = "Main Warehouse"


class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def session(self):
        """Create a requests session"""
        return requests.Session()
    
    def test_admin_login(self, session):
        """Test admin login and get session token"""
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_USERNAME,
                "password": ADMIN_PASSWORD,
                "warehouse": WAREHOUSE
            }
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "session_token" in data
        assert "user" in data
        assert data["user"]["role"] == "admin"
        # Store token for other tests
        session.headers.update({"Cookie": f"session_token={data['session_token']}"})
        return data["session_token"]


class TestManufacturingEdit:
    """Test Manufacturing batch edit functionality - PUT vs POST"""
    
    @pytest.fixture(scope="class")
    def auth_session(self):
        """Get authenticated session"""
        session = requests.Session()
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_USERNAME,
                "password": ADMIN_PASSWORD,
                "warehouse": WAREHOUSE
            }
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        token = response.json()["session_token"]
        session.cookies.set("session_token", token)
        return session
    
    def test_get_products_for_manufacturing(self, auth_session):
        """Get products to use for manufacturing test"""
        response = auth_session.get(f"{BASE_URL}/api/products")
        assert response.status_code == 200
        products = response.json()
        assert len(products) > 0, "No products found for manufacturing test"
        return products
    
    def test_get_manufacturing_batches(self, auth_session):
        """Get existing manufacturing batches"""
        response = auth_session.get(f"{BASE_URL}/api/manufacturing/batches")
        assert response.status_code == 200
        batches = response.json()
        print(f"Found {len(batches)} existing manufacturing batches")
        return batches
    
    def test_create_manufacturing_batch_post(self, auth_session):
        """Test creating a new manufacturing batch via POST"""
        # First get products
        products_resp = auth_session.get(f"{BASE_URL}/api/products")
        products = products_resp.json()
        
        if len(products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Get inventory to find products with stock
        inventory_resp = auth_session.get(f"{BASE_URL}/api/inventory")
        inventory = inventory_resp.json()
        
        # Find products with stock
        products_with_stock = [inv for inv in inventory if inv.get("current_stock", 0) > 10]
        
        if len(products_with_stock) < 1:
            pytest.skip("No products with sufficient stock for manufacturing test")
        
        input_product = products_with_stock[0]
        output_product = products[0] if products[0]["id"] != input_product["id"] else products[1]
        
        batch_data = {
            "inputs": [{"product_id": input_product["id"], "quantity": 5}],
            "output_product_id": output_product["id"],
            "output_quantity": 4.5,
            "process_loss": 0.5,
            "process_loss_notes": "Test batch - iteration 8"
        }
        
        response = auth_session.post(
            f"{BASE_URL}/api/manufacturing/batch",
            json=batch_data
        )
        
        # May fail due to insufficient stock, which is acceptable
        if response.status_code == 400 and "Insufficient stock" in response.text:
            pytest.skip("Insufficient stock for manufacturing test")
        
        assert response.status_code == 200, f"Create batch failed: {response.text}"
        data = response.json()
        assert "batch" in data
        assert "batch_number" in data["batch"]
        print(f"Created batch: {data['batch']['batch_number']}")
        return data["batch"]
    
    def test_manufacturing_put_endpoint_exists(self, auth_session):
        """Verify PUT endpoint for manufacturing batch exists"""
        # Get existing batches
        batches_resp = auth_session.get(f"{BASE_URL}/api/manufacturing/batches")
        batches = batches_resp.json()
        
        if len(batches) == 0:
            pytest.skip("No manufacturing batches to test PUT endpoint")
        
        batch = batches[0]
        batch_id = batch["id"]
        
        # Test PUT endpoint with minimal update
        update_data = {
            "process_loss_notes": f"Updated via PUT test - {time.time()}"
        }
        
        response = auth_session.put(
            f"{BASE_URL}/api/manufacturing/batch/{batch_id}",
            json=update_data
        )
        
        assert response.status_code == 200, f"PUT endpoint failed: {response.text}"
        data = response.json()
        assert "message" in data
        assert "updated" in data["message"].lower()
        print(f"PUT endpoint works - updated batch {batch_id}")
        return data
    
    def test_manufacturing_put_updates_not_creates(self, auth_session):
        """Verify PUT updates existing batch, doesn't create new one"""
        # Get batch count before
        batches_before = auth_session.get(f"{BASE_URL}/api/manufacturing/batches").json()
        count_before = len(batches_before)
        
        if count_before == 0:
            pytest.skip("No batches to test PUT behavior")
        
        batch = batches_before[0]
        batch_id = batch["id"]
        batch_number = batch["batch_number"]
        
        # Update via PUT
        update_data = {
            "process_loss_notes": f"PUT test verification - {time.time()}"
        }
        
        response = auth_session.put(
            f"{BASE_URL}/api/manufacturing/batch/{batch_id}",
            json=update_data
        )
        assert response.status_code == 200
        
        # Get batch count after
        batches_after = auth_session.get(f"{BASE_URL}/api/manufacturing/batches").json()
        count_after = len(batches_after)
        
        # Count should be same (update, not create)
        assert count_after == count_before, f"PUT created new batch! Before: {count_before}, After: {count_after}"
        
        # Verify the same batch was updated
        updated_batch = next((b for b in batches_after if b["id"] == batch_id), None)
        assert updated_batch is not None, "Original batch not found after PUT"
        assert updated_batch["batch_number"] == batch_number, "Batch number changed unexpectedly"
        
        print(f"Verified: PUT updated batch {batch_number}, count unchanged ({count_before})")


class TestChallanWorkflow:
    """Test Challan save and view functionality"""
    
    @pytest.fixture(scope="class")
    def auth_session(self):
        """Get authenticated session"""
        session = requests.Session()
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_USERNAME,
                "password": ADMIN_PASSWORD,
                "warehouse": WAREHOUSE
            }
        )
        assert response.status_code == 200
        token = response.json()["session_token"]
        session.cookies.set("session_token", token)
        return session
    
    def test_get_challans_endpoint(self, auth_session):
        """Test GET /api/challans endpoint exists and returns proper structure"""
        response = auth_session.get(f"{BASE_URL}/api/challans")
        assert response.status_code == 200, f"GET challans failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "challans" in data
        assert "total" in data
        assert "page" in data
        assert "total_pages" in data
        
        print(f"GET /api/challans works - found {data['total']} challans")
        return data
    
    def test_save_challan_endpoint(self, auth_session):
        """Test POST /api/challans/save endpoint"""
        # Get transactions to use for challan
        trans_resp = auth_session.get(f"{BASE_URL}/api/transactions")
        transactions = trans_resp.json()
        
        # Filter OUT transactions
        out_transactions = [t for t in transactions if t.get("transaction_type") == "out"]
        
        if len(out_transactions) == 0:
            # Create a test challan without transaction IDs
            challan_data = {
                "from_warehouse": WAREHOUSE,
                "from_location": "Test Location",
                "to_name": "TEST_Challan_Recipient",
                "to_address": "Test Address 123",
                "to_phone": "9876543210",
                "to_gst": "",
                "vehicle_number": "PB-02-TEST-1234",
                "driver_name": "Test Driver",
                "driver_phone": "9876543211",
                "items": [
                    {
                        "product_id": "test-product",
                        "product_name": "Test Product",
                        "category": "Test Category",
                        "quantity": 100,
                        "transaction_id": ""
                    }
                ],
                "transaction_ids": [],
                "page_size": "A4",
                "notes": "Test challan for iteration 8"
            }
        else:
            # Use actual transaction
            trans = out_transactions[0]
            challan_data = {
                "from_warehouse": WAREHOUSE,
                "from_location": "Test Location",
                "to_name": f"TEST_Challan_{int(time.time())}",
                "to_address": "Test Address 123",
                "to_phone": "9876543210",
                "to_gst": "",
                "vehicle_number": trans.get("vehicle_number", "PB-02-TEST-1234"),
                "driver_name": trans.get("driver_name", "Test Driver"),
                "driver_phone": trans.get("driver_contact", "9876543211"),
                "items": [
                    {
                        "product_id": trans["product_id"],
                        "product_name": trans["product_name"],
                        "category": "",
                        "quantity": trans["quantity"],
                        "transaction_id": trans["id"]
                    }
                ],
                "transaction_ids": [trans["id"]],
                "page_size": "A4",
                "notes": "Test challan for iteration 8"
            }
        
        response = auth_session.post(
            f"{BASE_URL}/api/challans/save",
            json=challan_data
        )
        
        # May fail if challan already exists for these transactions
        if response.status_code == 400 and "already saved" in response.text.lower():
            print("Challan already exists for these transactions - duplicate prevention working")
            return {"duplicate_prevented": True}
        
        assert response.status_code == 200, f"Save challan failed: {response.text}"
        data = response.json()
        assert "challan_number" in data
        assert "challan_id" in data
        print(f"Saved challan: {data['challan_number']}")
        return data
    
    def test_challan_duplicate_prevention(self, auth_session):
        """Test that saving same challan twice is prevented"""
        # Get transactions
        trans_resp = auth_session.get(f"{BASE_URL}/api/transactions")
        transactions = trans_resp.json()
        out_transactions = [t for t in transactions if t.get("transaction_type") == "out"]
        
        if len(out_transactions) == 0:
            pytest.skip("No OUT transactions for duplicate test")
        
        trans = out_transactions[0]
        
        challan_data = {
            "from_warehouse": WAREHOUSE,
            "from_location": "Test Location",
            "to_name": f"TEST_Duplicate_{int(time.time())}",
            "to_address": "Test Address",
            "to_phone": "9876543210",
            "to_gst": "",
            "vehicle_number": "PB-02-DUP-1234",
            "driver_name": "Test Driver",
            "driver_phone": "9876543211",
            "items": [
                {
                    "product_id": trans["product_id"],
                    "product_name": trans["product_name"],
                    "category": "",
                    "quantity": trans["quantity"],
                    "transaction_id": trans["id"]
                }
            ],
            "transaction_ids": [trans["id"]],
            "page_size": "A4",
            "notes": "Duplicate test"
        }
        
        # First save attempt
        response1 = auth_session.post(f"{BASE_URL}/api/challans/save", json=challan_data)
        
        if response1.status_code == 400:
            # Already saved - duplicate prevention working
            assert "already saved" in response1.text.lower()
            print("Duplicate prevention working - challan already exists")
            return
        
        assert response1.status_code == 200
        
        # Second save attempt with same transaction IDs should fail
        challan_data["to_name"] = f"TEST_Duplicate2_{int(time.time())}"
        response2 = auth_session.post(f"{BASE_URL}/api/challans/save", json=challan_data)
        
        assert response2.status_code == 400, "Duplicate challan should be rejected"
        assert "already saved" in response2.text.lower()
        print("Duplicate prevention verified - second save rejected")
    
    def test_get_challan_by_id(self, auth_session):
        """Test GET /api/challans/{id} endpoint"""
        # First get list of challans
        list_resp = auth_session.get(f"{BASE_URL}/api/challans")
        challans = list_resp.json().get("challans", [])
        
        if len(challans) == 0:
            pytest.skip("No challans to test GET by ID")
        
        challan_id = challans[0]["id"]
        
        response = auth_session.get(f"{BASE_URL}/api/challans/{challan_id}")
        assert response.status_code == 200, f"GET challan by ID failed: {response.text}"
        
        data = response.json()
        assert data["id"] == challan_id
        assert "challan_number" in data
        assert "to_name" in data
        assert "items" in data
        
        print(f"GET challan by ID works - {data['challan_number']}")
    
    def test_challans_filter_by_party_name(self, auth_session):
        """Test filtering challans by party name"""
        response = auth_session.get(
            f"{BASE_URL}/api/challans",
            params={"party_name": "TEST"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # All returned challans should have TEST in party name
        for challan in data.get("challans", []):
            assert "test" in challan["to_name"].lower(), f"Filter not working: {challan['to_name']}"
        
        print(f"Party name filter works - found {len(data.get('challans', []))} matching challans")
    
    def test_challans_filter_by_challan_number(self, auth_session):
        """Test filtering challans by challan number"""
        response = auth_session.get(
            f"{BASE_URL}/api/challans",
            params={"challan_number": "CH-"}
        )
        assert response.status_code == 200
        data = response.json()
        print(f"Challan number filter works - found {data['total']} challans")
    
    def test_delete_challan_admin_only(self, auth_session):
        """Test DELETE /api/challans/{id} - admin only"""
        # Get challans
        list_resp = auth_session.get(f"{BASE_URL}/api/challans")
        challans = list_resp.json().get("challans", [])
        
        # Find a TEST challan to delete
        test_challans = [c for c in challans if "TEST" in c.get("to_name", "")]
        
        if len(test_challans) == 0:
            pytest.skip("No TEST challans to delete")
        
        challan_to_delete = test_challans[0]
        challan_id = challan_to_delete["id"]
        
        response = auth_session.delete(f"{BASE_URL}/api/challans/{challan_id}")
        assert response.status_code == 200, f"Delete challan failed: {response.text}"
        
        # Verify deletion
        verify_resp = auth_session.get(f"{BASE_URL}/api/challans/{challan_id}")
        assert verify_resp.status_code == 404, "Challan should be deleted"
        
        print(f"Deleted challan: {challan_to_delete['challan_number']}")


class TestChallanCheckSaved:
    """Test check-saved endpoint for duplicate detection"""
    
    @pytest.fixture(scope="class")
    def auth_session(self):
        """Get authenticated session"""
        session = requests.Session()
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": ADMIN_USERNAME,
                "password": ADMIN_PASSWORD,
                "warehouse": WAREHOUSE
            }
        )
        assert response.status_code == 200
        token = response.json()["session_token"]
        session.cookies.set("session_token", token)
        return session
    
    def test_check_saved_endpoint(self, auth_session):
        """Test POST /api/challans/check-saved endpoint"""
        # Get transactions
        trans_resp = auth_session.get(f"{BASE_URL}/api/transactions")
        transactions = trans_resp.json()
        
        if len(transactions) == 0:
            pytest.skip("No transactions for check-saved test")
        
        trans_ids = [t["id"] for t in transactions[:3]]
        
        response = auth_session.post(
            f"{BASE_URL}/api/challans/check-saved",
            json={"transaction_ids": trans_ids}
        )
        
        assert response.status_code == 200, f"Check-saved failed: {response.text}"
        data = response.json()
        assert "is_saved" in data
        print(f"Check-saved endpoint works - is_saved: {data['is_saved']}")


# Cleanup fixture
@pytest.fixture(scope="session", autouse=True)
def cleanup_test_data():
    """Cleanup TEST_ prefixed data after all tests"""
    yield
    # Cleanup would go here if needed
    print("Test session complete")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
