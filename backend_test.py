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
    print("🚀 Starting Inventory Management API Tests")
    print("=" * 50)
    
    tester = InventoryAPITester()
    
    # Test data
    test_products = [
        {
            "product_name": "Organic Wheat Flour",
            "vendor": "Green Valley Farms",
            "category": "Flours",
            "in_stock": 100,
            "out_stock": 10
        },
        {
            "product_name": "Basmati Rice",
            "vendor": "Premium Grains Co",
            "category": "Grains",
            "in_stock": 50,
            "out_stock": 5
        },
        {
            "product_name": "Turmeric Powder",
            "vendor": "Spice Masters",
            "category": "Spices",
            "in_stock": 25,
            "out_stock": 0
        }
    ]

    # 1. Test creating products
    print("\n📝 TESTING PRODUCT CREATION")
    print("-" * 30)
    created_ids = []
    for product in test_products:
        product_id = tester.test_create_product(product)
        if product_id:
            created_ids.append(product_id)

    # 2. Test getting all products
    print("\n📋 TESTING PRODUCT RETRIEVAL")
    print("-" * 30)
    all_products = tester.test_get_all_products()

    # 3. Test getting individual products
    for product_id in created_ids[:2]:  # Test first 2 products
        success, product = tester.test_get_product_by_id(product_id)
        if success:
            current_stock = product['in_stock'] - product['out_stock']
            print(f"   Current stock calculation: {product['in_stock']} - {product['out_stock']} = {current_stock}")

    # 4. Test updating a product
    print("\n✏️ TESTING PRODUCT UPDATES")
    print("-" * 30)
    if created_ids:
        update_data = {
            "product_name": "Updated Organic Wheat Flour",
            "in_stock": 120,
            "out_stock": 15
        }
        tester.test_update_product(created_ids[0], update_data)

    # 5. Test error handling
    print("\n🚫 TESTING ERROR HANDLING")
    print("-" * 30)
    tester.test_get_nonexistent_product()
    tester.test_update_nonexistent_product()
    tester.test_delete_nonexistent_product()
    tester.test_create_invalid_product()

    # 6. Test deleting products (cleanup)
    print("\n🗑️ TESTING PRODUCT DELETION")
    print("-" * 30)
    for product_id in created_ids:
        tester.test_delete_product(product_id)

    # 7. Verify deletion worked
    final_products = tester.test_get_all_products()

    # Print final results
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)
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