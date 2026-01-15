import requests
import sys
import json
from datetime import datetime

class InventoryAPITester:
    def __init__(self, base_url="https://stock-management-30.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_products = []
        self.created_vendors = []
        self.created_transactions = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            print(f"   Status: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if method == 'POST' and 'id' in response_data:
                        print(f"   Created product ID: {response_data['id']}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Response text: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_create_product(self, product_data):
        """Test creating a product"""
        success, response = self.run_test(
            f"Create Product - {product_data['product_name']}",
            "POST",
            "products",
            200,
            data=product_data
        )
        if success and 'id' in response:
            self.created_products.append(response['id'])
            return response['id']
        return None

    def test_create_vendor(self, vendor_data):
        """Test creating a vendor"""
        success, response = self.run_test(
            f"Create Vendor - {vendor_data['vendor_name']}",
            "POST",
            "vendors",
            200,
            data=vendor_data
        )
        if success and 'id' in response:
            self.created_vendors.append(response['id'])
            return response['id']
        return None

    def test_create_transaction(self, transaction_data):
        """Test creating a transaction"""
        success, response = self.run_test(
            f"Create Transaction - {transaction_data['transaction_type']} {transaction_data['quantity']}kg",
            "POST",
            "transactions",
            200,
            data=transaction_data
        )
        if success and 'id' in response:
            self.created_transactions.append(response['id'])
            return response['id']
        return None

    def test_get_all_products(self):
        """Test getting all products"""
        success, response = self.run_test(
            "Get All Products",
            "GET",
            "products",
            200
        )
        if success:
            print(f"   Found {len(response)} products")
            return response
        return []

    def test_get_all_vendors(self):
        """Test getting all vendors"""
        success, response = self.run_test(
            "Get All Vendors",
            "GET",
            "vendors",
            200
        )
        if success:
            print(f"   Found {len(response)} vendors")
            return response
        return []

    def test_get_all_transactions(self):
        """Test getting all transactions"""
        success, response = self.run_test(
            "Get All Transactions",
            "GET",
            "transactions",
            200
        )
        if success:
            print(f"   Found {len(response)} transactions")
            return response
        return []

    def test_get_inventory(self):
        """Test getting calculated inventory"""
        success, response = self.run_test(
            "Get Inventory",
            "GET",
            "inventory",
            200
        )
        if success:
            print(f"   Found {len(response)} inventory items")
            return response
        return []

    def test_get_product_by_id(self, product_id):
        """Test getting a product by ID"""
        success, response = self.run_test(
            f"Get Product by ID - {product_id}",
            "GET",
            f"products/{product_id}",
            200
        )
        return success, response

    def test_get_vendor_by_id(self, vendor_id):
        """Test getting a vendor by ID"""
        success, response = self.run_test(
            f"Get Vendor by ID - {vendor_id}",
            "GET",
            f"vendors/{vendor_id}",
            200
        )
        return success, response

    def test_update_product(self, product_id, update_data):
        """Test updating a product"""
        success, response = self.run_test(
            f"Update Product - {product_id}",
            "PUT",
            f"products/{product_id}",
            200,
            data=update_data
        )
        return success, response

    def test_update_vendor(self, vendor_id, update_data):
        """Test updating a vendor"""
        success, response = self.run_test(
            f"Update Vendor - {vendor_id}",
            "PUT",
            f"vendors/{vendor_id}",
            200,
            data=update_data
        )
        return success, response

    def test_delete_product(self, product_id):
        """Test deleting a product"""
        success, response = self.run_test(
            f"Delete Product - {product_id}",
            "DELETE",
            f"products/{product_id}",
            200
        )
        return success, response

    def test_delete_vendor(self, vendor_id):
        """Test deleting a vendor"""
        success, response = self.run_test(
            f"Delete Vendor - {vendor_id}",
            "DELETE",
            f"vendors/{vendor_id}",
            200
        )
        return success, response

    def test_delete_transaction(self, transaction_id):
        """Test deleting a transaction"""
        success, response = self.run_test(
            f"Delete Transaction - {transaction_id}",
            "DELETE",
            f"transactions/{transaction_id}",
            200
        )
        return success, response

    def test_delete_product_with_transactions(self, product_id):
        """Test deleting a product that has transactions (should fail)"""
        success, response = self.run_test(
            f"Delete Product with Transactions - {product_id}",
            "DELETE",
            f"products/{product_id}",
            400  # Should fail with 400
        )
        return success, response

    def test_delete_vendor_with_transactions(self, vendor_id):
        """Test deleting a vendor that has transactions (should fail)"""
        success, response = self.run_test(
            f"Delete Vendor with Transactions - {vendor_id}",
            "DELETE",
            f"vendors/{vendor_id}",
            400  # Should fail with 400
        )
        return success, response

    def test_get_nonexistent_product(self):
        """Test getting a non-existent product"""
        success, response = self.run_test(
            "Get Non-existent Product",
            "GET",
            "products/nonexistent-id",
            404
        )
        return success

    def test_get_nonexistent_vendor(self):
        """Test getting a non-existent vendor"""
        success, response = self.run_test(
            "Get Non-existent Vendor",
            "GET",
            "vendors/nonexistent-id",
            404
        )
        return success

    def test_update_nonexistent_product(self):
        """Test updating a non-existent product"""
        success, response = self.run_test(
            "Update Non-existent Product",
            "PUT",
            "products/nonexistent-id",
            404,
            data={"product_name": "Test"}
        )
        return success

    def test_delete_nonexistent_product(self):
        """Test deleting a non-existent product"""
        success, response = self.run_test(
            "Delete Non-existent Product",
            "DELETE",
            "products/nonexistent-id",
            404
        )
        return success

    def test_delete_nonexistent_product(self):
        """Test deleting a non-existent product"""
        success, response = self.run_test(
            "Delete Non-existent Product",
            "DELETE",
            "products/nonexistent-id",
            404
        )
        return success

    def test_create_invalid_product(self):
        """Test creating a product with invalid data"""
        invalid_data = {
            "product_name": "",  # Empty name
            "category": "Grains"
        }
        success, response = self.run_test(
            "Create Invalid Product (Empty Name)",
            "POST",
            "products",
            422,  # Validation error
            data=invalid_data
        )
        return success

    def test_create_invalid_transaction(self):
        """Test creating a transaction with invalid data"""
        invalid_data = {
            "product_id": "nonexistent-product",
            "vendor_id": "nonexistent-vendor", 
            "transaction_type": "in",
            "quantity": -5  # Negative quantity
        }
        success, response = self.run_test(
            "Create Invalid Transaction",
            "POST",
            "transactions",
            404,  # Product/vendor not found
            data=invalid_data
        )
        return success

    def test_transaction_filtering(self):
        """Test transaction filtering by product and vendor"""
        if not self.created_products or not self.created_vendors:
            return False
            
        # Test filtering by product
        success, response = self.run_test(
            "Filter Transactions by Product",
            "GET",
            "transactions",
            200,
            params={"product_id": self.created_products[0]}
        )
        
        if success:
            # Test filtering by vendor
            success2, response2 = self.run_test(
                "Filter Transactions by Vendor", 
                "GET",
                "transactions",
                200,
                params={"vendor_id": self.created_vendors[0]}
            )
            return success2
        return success

def main():
    print("🚀 Starting Transaction-Based Inventory Management API Tests")
    print("=" * 60)
    
    tester = InventoryAPITester()
    
    # Test data for products (master data)
    timestamp = datetime.now().strftime("%H%M%S")
    test_products = [
        {"product_name": f"Organic Wheat Flour {timestamp}", "category": "Flours"},
        {"product_name": f"Basmati Rice {timestamp}", "category": "Grains"},
        {"product_name": f"Turmeric Powder {timestamp}", "category": "Spices"}
    ]
    
    # Test data for vendors (master data)
    test_vendors = [
        {"vendor_name": f"Green Valley Farms {timestamp}", "contact": "contact@greenvalley.com"},
        {"vendor_name": f"Premium Grains Co {timestamp}", "contact": "9876543210"},
        {"vendor_name": f"Spice Masters {timestamp}", "contact": ""}
    ]

    # 1. Test creating products (master data)
    print("\n📝 TESTING PRODUCT MASTER DATA")
    print("-" * 40)
    created_product_ids = []
    for product in test_products:
        product_id = tester.test_create_product(product)
        if product_id:
            created_product_ids.append(product_id)

    # 2. Test creating vendors (master data)
    print("\n👥 TESTING VENDOR MASTER DATA")
    print("-" * 40)
    created_vendor_ids = []
    for vendor in test_vendors:
        vendor_id = tester.test_create_vendor(vendor)
        if vendor_id:
            created_vendor_ids.append(vendor_id)

    # 3. Test getting all master data
    print("\n📋 TESTING MASTER DATA RETRIEVAL")
    print("-" * 40)
    all_products = tester.test_get_all_products()
    all_vendors = tester.test_get_all_vendors()

    # 4. Test individual product/vendor retrieval
    if created_product_ids:
        tester.test_get_product_by_id(created_product_ids[0])
    if created_vendor_ids:
        tester.test_get_vendor_by_id(created_vendor_ids[0])

    # 5. Test creating transactions
    print("\n📦 TESTING TRANSACTION CREATION")
    print("-" * 40)
    created_transaction_ids = []
    if created_product_ids and created_vendor_ids:
        test_transactions = [
            {
                "product_id": created_product_ids[0],
                "vendor_id": created_vendor_ids[0],
                "transaction_type": "in",
                "quantity": 100.5,
                "notes": "Initial stock"
            },
            {
                "product_id": created_product_ids[0],
                "vendor_id": created_vendor_ids[1],
                "transaction_type": "out",
                "quantity": 10.25,
                "notes": "Sale to customer"
            },
            {
                "product_id": created_product_ids[1],
                "vendor_id": created_vendor_ids[0],
                "transaction_type": "in",
                "quantity": 50.0,
                "notes": "New shipment"
            }
        ]
        
        for transaction in test_transactions:
            transaction_id = tester.test_create_transaction(transaction)
            if transaction_id:
                created_transaction_ids.append(transaction_id)
    else:
        print("   Skipping transaction tests - no products or vendors available")

    # 6. Test inventory calculation
    print("\n📊 TESTING INVENTORY CALCULATION")
    print("-" * 40)
    inventory = tester.test_get_inventory()
    if inventory:
        for item in inventory[:3]:  # Show first 3 items
            print(f"   Product: {item['product_name']}")
            print(f"   In Stock: {item['in_stock']} kg")
            print(f"   Out Stock: {item['out_stock']} kg") 
            print(f"   Current Stock: {item['current_stock']} kg")
            print(f"   Threshold (10%): {item['threshold']:.2f} kg")
            print(f"   Latest Vendor: {item['vendor']}")
            print()

    # 7. Test transaction filtering and reports
    print("\n📈 TESTING TRANSACTION FILTERING")
    print("-" * 40)
    tester.test_get_all_transactions()
    tester.test_transaction_filtering()

    # 8. Test updating master data
    print("\n✏️ TESTING MASTER DATA UPDATES")
    print("-" * 40)
    if created_product_ids:
        update_data = {"product_name": "Updated Organic Wheat Flour", "category": "Flours"}
        tester.test_update_product(created_product_ids[0], update_data)
    
    if created_vendor_ids:
        update_data = {"vendor_name": "Updated Green Valley Farms", "contact": "new@greenvalley.com"}
        tester.test_update_vendor(created_vendor_ids[0], update_data)

    # 9. Test deletion validation (should fail for products/vendors with transactions)
    print("\n🚫 TESTING DELETION VALIDATION")
    print("-" * 40)
    if created_product_ids and created_transaction_ids:
        tester.test_delete_product_with_transactions(created_product_ids[0])
    if created_vendor_ids and created_transaction_ids:
        tester.test_delete_vendor_with_transactions(created_vendor_ids[0])

    # 10. Test error handling
    print("\n🚫 TESTING ERROR HANDLING")
    print("-" * 40)
    tester.test_get_nonexistent_product()
    tester.test_get_nonexistent_vendor()
    tester.test_update_nonexistent_product()
    tester.test_create_invalid_product()
    tester.test_create_invalid_transaction()

    # 11. Cleanup - delete transactions first, then master data
    print("\n🗑️ TESTING CLEANUP (Transactions first)")
    print("-" * 40)
    if created_transaction_ids:
        for transaction_id in created_transaction_ids:
            tester.test_delete_transaction(transaction_id)

    # Now delete products and vendors (should work after transactions are deleted)
    print("\n🗑️ TESTING MASTER DATA DELETION")
    print("-" * 40)
    if created_product_ids:
        for product_id in created_product_ids:
            tester.test_delete_product(product_id)
    
    if created_vendor_ids:
        for vendor_id in created_vendor_ids:
            tester.test_delete_vendor(vendor_id)

    # 12. Verify cleanup worked
    final_products = tester.test_get_all_products()
    final_vendors = tester.test_get_all_vendors()
    final_transactions = tester.test_get_all_transactions()

    # Print final results
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed / tester.tests_run * 100):.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())