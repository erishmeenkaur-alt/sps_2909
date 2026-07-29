"""
Test Manufacturing-Inventory Integration
Tests for: CREATE, UPDATE, DELETE manufacturing batches and their inventory effects

Features tested:
1. Manufacturing CREATE - raw materials deducted, finished goods added
2. Manufacturing CREATE - transactions have manufacturing_batch_id field
3. Manufacturing UPDATE - old transactions deleted, new ones created
4. Manufacturing DELETE - all linked transactions deleted, inventory restored
5. Warehouse filter - stock calculations use current warehouse only
6. Negative inventory prevention - cannot create batch if insufficient stock
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://challan-ready.preview.emergentagent.com').rstrip('/')


class TestManufacturingInventoryIntegration:
    """Test manufacturing-inventory integration"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login and get session token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        
        if login_response.status_code != 200:
            pytest.skip(f"Login failed: {login_response.text}")
        
        login_data = login_response.json()
        self.session_token = login_data.get("session_token")
        self.session.cookies.set("session_token", self.session_token)
        
        # Get products for testing
        products_response = self.session.get(f"{BASE_URL}/api/products")
        self.products = products_response.json() if products_response.status_code == 200 else []
        
        # Get initial inventory
        inventory_response = self.session.get(f"{BASE_URL}/api/inventory")
        self.initial_inventory = {
            item['id']: item for item in inventory_response.json()
        } if inventory_response.status_code == 200 else {}
        
        yield
        
        # Cleanup - no specific cleanup needed as we track test batches
    
    def get_inventory_for_product(self, product_id):
        """Helper to get current inventory for a product"""
        response = self.session.get(f"{BASE_URL}/api/inventory")
        if response.status_code == 200:
            for item in response.json():
                if item['id'] == product_id:
                    return item
        return None
    
    def get_transactions_for_batch(self, batch_id):
        """Helper to get transactions linked to a manufacturing batch"""
        response = self.session.get(f"{BASE_URL}/api/transactions")
        if response.status_code == 200:
            return [t for t in response.json() if t.get('manufacturing_batch_id') == batch_id]
        return []
    
    # ========== TEST: Manufacturing CREATE ==========
    
    def test_01_create_manufacturing_batch_deducts_raw_materials(self):
        """Test that creating a manufacturing batch deducts raw materials from inventory"""
        # Skip if not enough products
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find products with stock
        input_product = None
        output_product = None
        
        for p in self.products:
            inv = self.initial_inventory.get(p['id'])
            if inv and inv.get('current_stock', 0) >= 10:
                if input_product is None:
                    input_product = p
                elif output_product is None and p['id'] != input_product['id']:
                    output_product = p
                    break
        
        if not input_product or not output_product:
            pytest.skip("Need products with sufficient stock for testing")
        
        # Get initial stock
        initial_input_stock = self.initial_inventory[input_product['id']]['current_stock']
        initial_output_stock = self.initial_inventory.get(output_product['id'], {}).get('current_stock', 0)
        
        # Create manufacturing batch
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": 5}],
            "output_product_id": output_product['id'],
            "output_quantity": 4,
            "process_loss": 1,
            "process_loss_notes": "TEST batch - process loss"
        }
        
        response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        
        assert response.status_code == 200, f"Failed to create batch: {response.text}"
        
        batch_result = response.json()
        batch_id = batch_result.get('batch', {}).get('id') or batch_result.get('batch_id')
        
        assert batch_id is not None, "Batch ID not returned"
        
        # Store for cleanup
        self.test_batch_id = batch_id
        
        # Verify raw material was deducted
        new_input_inv = self.get_inventory_for_product(input_product['id'])
        assert new_input_inv is not None, "Could not get updated inventory"
        
        expected_input_stock = initial_input_stock - 5
        assert new_input_inv['current_stock'] == expected_input_stock, \
            f"Raw material not deducted correctly. Expected: {expected_input_stock}, Got: {new_input_inv['current_stock']}"
        
        print(f"✓ Raw material deducted: {initial_input_stock} -> {new_input_inv['current_stock']}")
    
    def test_02_create_manufacturing_batch_adds_finished_goods(self):
        """Test that creating a manufacturing batch adds finished goods to inventory"""
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find products with stock
        input_product = None
        output_product = None
        
        for p in self.products:
            inv = self.initial_inventory.get(p['id'])
            if inv and inv.get('current_stock', 0) >= 10:
                if input_product is None:
                    input_product = p
                elif output_product is None and p['id'] != input_product['id']:
                    output_product = p
                    break
        
        if not input_product or not output_product:
            pytest.skip("Need products with sufficient stock for testing")
        
        # Get initial output stock
        initial_output_stock = self.initial_inventory.get(output_product['id'], {}).get('current_stock', 0)
        
        # Create manufacturing batch
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": 3}],
            "output_product_id": output_product['id'],
            "output_quantity": 2.5,
            "process_loss": 0.5
        }
        
        response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        assert response.status_code == 200, f"Failed to create batch: {response.text}"
        
        batch_result = response.json()
        batch_id = batch_result.get('batch', {}).get('id') or batch_result.get('batch_id')
        
        # Verify finished goods were added
        new_output_inv = self.get_inventory_for_product(output_product['id'])
        assert new_output_inv is not None, "Could not get updated inventory"
        
        expected_output_stock = initial_output_stock + 2.5
        assert new_output_inv['current_stock'] == expected_output_stock, \
            f"Finished goods not added correctly. Expected: {expected_output_stock}, Got: {new_output_inv['current_stock']}"
        
        print(f"✓ Finished goods added: {initial_output_stock} -> {new_output_inv['current_stock']}")
    
    def test_03_create_manufacturing_batch_has_manufacturing_batch_id(self):
        """Test that transactions created by manufacturing have manufacturing_batch_id field"""
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find products with stock
        input_product = None
        output_product = None
        
        for p in self.products:
            inv = self.initial_inventory.get(p['id'])
            if inv and inv.get('current_stock', 0) >= 10:
                if input_product is None:
                    input_product = p
                elif output_product is None and p['id'] != input_product['id']:
                    output_product = p
                    break
        
        if not input_product or not output_product:
            pytest.skip("Need products with sufficient stock for testing")
        
        # Create manufacturing batch
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": 2}],
            "output_product_id": output_product['id'],
            "output_quantity": 1.5,
            "process_loss": 0.5
        }
        
        response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        assert response.status_code == 200, f"Failed to create batch: {response.text}"
        
        batch_result = response.json()
        batch_id = batch_result.get('batch', {}).get('id') or batch_result.get('batch_id')
        
        # Get transactions for this batch
        transactions = self.get_transactions_for_batch(batch_id)
        
        assert len(transactions) >= 2, f"Expected at least 2 transactions, got {len(transactions)}"
        
        # Verify all transactions have manufacturing_batch_id
        for trans in transactions:
            assert trans.get('manufacturing_batch_id') == batch_id, \
                f"Transaction {trans['id']} missing manufacturing_batch_id"
        
        print(f"✓ All {len(transactions)} transactions have manufacturing_batch_id field")
    
    # ========== TEST: Manufacturing UPDATE ==========
    
    def test_04_update_manufacturing_batch_deletes_old_transactions(self):
        """Test that updating a manufacturing batch deletes old transactions first"""
        # Get existing batches
        batches_response = self.session.get(f"{BASE_URL}/api/manufacturing/batches")
        batches = batches_response.json() if batches_response.status_code == 200 else []
        
        if not batches:
            pytest.skip("No existing manufacturing batches to test update")
        
        # Use the first batch
        test_batch = batches[0]
        batch_id = test_batch['id']
        
        # Get transactions before update
        trans_before = self.get_transactions_for_batch(batch_id)
        
        # Get inventory before update
        inv_before = {}
        for inp in test_batch.get('inputs', []):
            inv_before[inp['product_id']] = self.get_inventory_for_product(inp['product_id'])
        inv_before[test_batch['output_product_id']] = self.get_inventory_for_product(test_batch['output_product_id'])
        
        # Update the batch with same values (should recreate transactions)
        update_data = {
            "inputs": test_batch.get('inputs', []),
            "output_product_id": test_batch['output_product_id'],
            "output_quantity": test_batch['output_quantity'],
            "process_loss": test_batch.get('process_loss', 0)
        }
        
        response = self.session.put(f"{BASE_URL}/api/manufacturing/batch/{batch_id}", json=update_data)
        
        assert response.status_code == 200, f"Failed to update batch: {response.text}"
        
        # Get transactions after update
        trans_after = self.get_transactions_for_batch(batch_id)
        
        # Verify transactions were recreated (different IDs)
        trans_ids_before = set(t['id'] for t in trans_before)
        trans_ids_after = set(t['id'] for t in trans_after)
        
        # If batch had manufacturing_batch_id, old transactions should be deleted
        if trans_before:
            assert trans_ids_before != trans_ids_after, \
                "Transactions should have been recreated with new IDs"
        
        print(f"✓ Update recreated transactions: {len(trans_before)} -> {len(trans_after)}")
    
    def test_05_update_manufacturing_batch_inventory_reflects_changes(self):
        """Test that updating a manufacturing batch correctly updates inventory"""
        # Get existing batches
        batches_response = self.session.get(f"{BASE_URL}/api/manufacturing/batches")
        batches = batches_response.json() if batches_response.status_code == 200 else []
        
        if not batches:
            pytest.skip("No existing manufacturing batches to test update")
        
        # Use the first batch
        test_batch = batches[0]
        batch_id = test_batch['id']
        
        # Get inventory before update
        output_inv_before = self.get_inventory_for_product(test_batch['output_product_id'])
        
        # Update with different output quantity
        new_output_qty = test_batch['output_quantity'] + 10
        
        update_data = {
            "inputs": test_batch.get('inputs', []),
            "output_product_id": test_batch['output_product_id'],
            "output_quantity": new_output_qty,
            "process_loss": test_batch.get('process_loss', 0)
        }
        
        response = self.session.put(f"{BASE_URL}/api/manufacturing/batch/{batch_id}", json=update_data)
        
        assert response.status_code == 200, f"Failed to update batch: {response.text}"
        
        # Get inventory after update
        output_inv_after = self.get_inventory_for_product(test_batch['output_product_id'])
        
        # Verify inventory changed by the difference
        expected_change = new_output_qty - test_batch['output_quantity']
        actual_change = output_inv_after['current_stock'] - output_inv_before['current_stock']
        
        assert abs(actual_change - expected_change) < 0.01, \
            f"Inventory change incorrect. Expected: {expected_change}, Got: {actual_change}"
        
        print(f"✓ Inventory correctly updated: change of {actual_change}")
        
        # Revert the change
        revert_data = {
            "inputs": test_batch.get('inputs', []),
            "output_product_id": test_batch['output_product_id'],
            "output_quantity": test_batch['output_quantity'],
            "process_loss": test_batch.get('process_loss', 0)
        }
        self.session.put(f"{BASE_URL}/api/manufacturing/batch/{batch_id}", json=revert_data)
    
    # ========== TEST: Manufacturing DELETE ==========
    
    def test_06_delete_manufacturing_batch_deletes_transactions(self):
        """Test that deleting a manufacturing batch deletes all linked transactions"""
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find products with stock
        input_product = None
        output_product = None
        
        for p in self.products:
            inv = self.get_inventory_for_product(p['id'])
            if inv and inv.get('current_stock', 0) >= 10:
                if input_product is None:
                    input_product = p
                elif output_product is None and p['id'] != input_product['id']:
                    output_product = p
                    break
        
        if not input_product or not output_product:
            pytest.skip("Need products with sufficient stock for testing")
        
        # Create a batch to delete
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": 2}],
            "output_product_id": output_product['id'],
            "output_quantity": 1.5,
            "process_loss": 0.5
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        assert create_response.status_code == 200, f"Failed to create batch: {create_response.text}"
        
        batch_result = create_response.json()
        batch_id = batch_result.get('batch', {}).get('id') or batch_result.get('batch_id')
        
        # Verify transactions exist
        trans_before = self.get_transactions_for_batch(batch_id)
        assert len(trans_before) >= 2, "Transactions should exist before delete"
        
        # Delete the batch
        delete_response = self.session.delete(f"{BASE_URL}/api/manufacturing/batch/{batch_id}")
        assert delete_response.status_code == 200, f"Failed to delete batch: {delete_response.text}"
        
        # Verify transactions are deleted
        trans_after = self.get_transactions_for_batch(batch_id)
        assert len(trans_after) == 0, f"Transactions should be deleted, but found {len(trans_after)}"
        
        print(f"✓ All {len(trans_before)} transactions deleted with batch")
    
    def test_07_delete_manufacturing_batch_restores_inventory(self):
        """Test that deleting a manufacturing batch restores inventory correctly"""
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find products with stock
        input_product = None
        output_product = None
        
        for p in self.products:
            inv = self.get_inventory_for_product(p['id'])
            if inv and inv.get('current_stock', 0) >= 10:
                if input_product is None:
                    input_product = p
                elif output_product is None and p['id'] != input_product['id']:
                    output_product = p
                    break
        
        if not input_product or not output_product:
            pytest.skip("Need products with sufficient stock for testing")
        
        # Get inventory before creating batch
        input_inv_before = self.get_inventory_for_product(input_product['id'])
        output_inv_before = self.get_inventory_for_product(output_product['id'])
        
        input_stock_before = input_inv_before['current_stock']
        output_stock_before = output_inv_before['current_stock']
        
        # Create a batch
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": 5}],
            "output_product_id": output_product['id'],
            "output_quantity": 4,
            "process_loss": 1
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        assert create_response.status_code == 200
        
        batch_result = create_response.json()
        batch_id = batch_result.get('batch', {}).get('id') or batch_result.get('batch_id')
        
        # Verify inventory changed
        input_inv_after_create = self.get_inventory_for_product(input_product['id'])
        output_inv_after_create = self.get_inventory_for_product(output_product['id'])
        
        assert input_inv_after_create['current_stock'] == input_stock_before - 5
        assert output_inv_after_create['current_stock'] == output_stock_before + 4
        
        # Delete the batch
        delete_response = self.session.delete(f"{BASE_URL}/api/manufacturing/batch/{batch_id}")
        assert delete_response.status_code == 200
        
        # Verify inventory is restored
        input_inv_after_delete = self.get_inventory_for_product(input_product['id'])
        output_inv_after_delete = self.get_inventory_for_product(output_product['id'])
        
        assert input_inv_after_delete['current_stock'] == input_stock_before, \
            f"Input stock not restored. Expected: {input_stock_before}, Got: {input_inv_after_delete['current_stock']}"
        
        assert output_inv_after_delete['current_stock'] == output_stock_before, \
            f"Output stock not restored. Expected: {output_stock_before}, Got: {output_inv_after_delete['current_stock']}"
        
        print(f"✓ Inventory restored: Input {input_stock_before}, Output {output_stock_before}")
    
    # ========== TEST: Negative Inventory Prevention ==========
    
    def test_08_cannot_create_batch_with_insufficient_stock(self):
        """Test that creating a batch fails if there's insufficient stock"""
        if len(self.products) < 2:
            pytest.skip("Need at least 2 products for manufacturing test")
        
        # Find any two products
        input_product = self.products[0]
        output_product = self.products[1] if len(self.products) > 1 else self.products[0]
        
        # Get current stock
        input_inv = self.get_inventory_for_product(input_product['id'])
        current_stock = input_inv['current_stock'] if input_inv else 0
        
        # Try to create batch with more than available stock
        batch_data = {
            "inputs": [{"product_id": input_product['id'], "quantity": current_stock + 1000}],
            "output_product_id": output_product['id'],
            "output_quantity": current_stock + 900,
            "process_loss": 100
        }
        
        response = self.session.post(f"{BASE_URL}/api/manufacturing/batch", json=batch_data)
        
        assert response.status_code == 400, \
            f"Should fail with insufficient stock, but got {response.status_code}"
        
        error_detail = response.json().get('detail', '')
        assert 'insufficient' in error_detail.lower() or 'stock' in error_detail.lower(), \
            f"Error should mention insufficient stock: {error_detail}"
        
        print(f"✓ Correctly rejected batch with insufficient stock: {error_detail}")
    
    # ========== TEST: Warehouse Filter ==========
    
    def test_09_stock_calculation_uses_warehouse_filter(self):
        """Test that stock calculations only use transactions from current warehouse"""
        # This test verifies the warehouse filter is applied in stock calculations
        # by checking that the inventory endpoint returns warehouse-specific data
        
        response = self.session.get(f"{BASE_URL}/api/inventory")
        assert response.status_code == 200
        
        inventory = response.json()
        
        # All inventory items should be for Main Warehouse
        for item in inventory:
            assert item.get('warehouse') == 'Main Warehouse', \
                f"Inventory item {item['product_name']} has wrong warehouse: {item.get('warehouse')}"
        
        print(f"✓ All {len(inventory)} inventory items are for Main Warehouse")
    
    # ========== TEST: API Endpoints Exist ==========
    
    def test_10_delete_endpoint_exists(self):
        """Test that DELETE /api/manufacturing/batch/{batch_id} endpoint exists"""
        # Try to delete a non-existent batch - should return 404, not 405
        response = self.session.delete(f"{BASE_URL}/api/manufacturing/batch/non-existent-id")
        
        # 404 means endpoint exists but batch not found
        # 405 would mean endpoint doesn't exist
        assert response.status_code in [404, 200], \
            f"DELETE endpoint should exist. Got status {response.status_code}"
        
        print(f"✓ DELETE endpoint exists (returned {response.status_code})")
    
    def test_11_update_endpoint_exists(self):
        """Test that PUT /api/manufacturing/batch/{batch_id} endpoint exists"""
        # Try to update a non-existent batch - should return 404, not 405
        update_data = {
            "inputs": [],
            "output_product_id": "test",
            "output_quantity": 1
        }
        response = self.session.put(
            f"{BASE_URL}/api/manufacturing/batch/non-existent-id",
            json=update_data
        )
        
        # 404 means endpoint exists but batch not found
        # 405 would mean endpoint doesn't exist
        assert response.status_code in [404, 422, 200], \
            f"PUT endpoint should exist. Got status {response.status_code}"
        
        print(f"✓ PUT endpoint exists (returned {response.status_code})")


class TestManufacturingBatchesAPI:
    """Test manufacturing batches API endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login and get session token"""
        self.session = requests.Session()
        
        # Login as admin
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            params={
                "email": "pawandeep",
                "password": "Rasleen@123",
                "warehouse": "Main Warehouse"
            }
        )
        
        if login_response.status_code != 200:
            pytest.skip(f"Login failed: {login_response.text}")
        
        login_data = login_response.json()
        self.session_token = login_data.get("session_token")
        self.session.cookies.set("session_token", self.session_token)
    
    def test_get_manufacturing_batches(self):
        """Test GET /api/manufacturing/batches returns list"""
        response = self.session.get(f"{BASE_URL}/api/manufacturing/batches")
        
        assert response.status_code == 200
        batches = response.json()
        assert isinstance(batches, list)
        
        print(f"✓ GET /api/manufacturing/batches returned {len(batches)} batches")
    
    def test_get_single_batch(self):
        """Test GET /api/manufacturing/batch/{batch_id} returns batch details"""
        # First get list of batches
        list_response = self.session.get(f"{BASE_URL}/api/manufacturing/batches")
        batches = list_response.json() if list_response.status_code == 200 else []
        
        if not batches:
            pytest.skip("No batches to test")
        
        batch_id = batches[0]['id']
        response = self.session.get(f"{BASE_URL}/api/manufacturing/batch/{batch_id}")
        
        assert response.status_code == 200
        batch = response.json()
        assert batch['id'] == batch_id
        
        print(f"✓ GET /api/manufacturing/batch/{batch_id} returned batch details")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
