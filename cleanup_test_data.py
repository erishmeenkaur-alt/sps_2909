import requests

BASE_URL = "https://stock-management-30.preview.emergentagent.com/api"

def cleanup_all_data():
    print("🧹 Cleaning up test data...")
    
    # Get all transactions and delete them first
    try:
        response = requests.get(f"{BASE_URL}/transactions")
        if response.status_code == 200:
            transactions = response.json()
            print(f"Found {len(transactions)} transactions to delete")
            for trans in transactions:
                delete_response = requests.delete(f"{BASE_URL}/transactions/{trans['id']}")
                if delete_response.status_code == 200:
                    print(f"✅ Deleted transaction {trans['id']}")
                else:
                    print(f"❌ Failed to delete transaction {trans['id']}")
    except Exception as e:
        print(f"Error cleaning transactions: {e}")
    
    # Get all products and delete them
    try:
        response = requests.get(f"{BASE_URL}/products")
        if response.status_code == 200:
            products = response.json()
            print(f"Found {len(products)} products to delete")
            for product in products:
                delete_response = requests.delete(f"{BASE_URL}/products/{product['id']}")
                if delete_response.status_code == 200:
                    print(f"✅ Deleted product {product['product_name']}")
                else:
                    print(f"❌ Failed to delete product {product['product_name']}: {delete_response.text}")
    except Exception as e:
        print(f"Error cleaning products: {e}")
    
    # Get all vendors and delete them
    try:
        response = requests.get(f"{BASE_URL}/vendors")
        if response.status_code == 200:
            vendors = response.json()
            print(f"Found {len(vendors)} vendors to delete")
            for vendor in vendors:
                delete_response = requests.delete(f"{BASE_URL}/vendors/{vendor['id']}")
                if delete_response.status_code == 200:
                    print(f"✅ Deleted vendor {vendor['vendor_name']}")
                else:
                    print(f"❌ Failed to delete vendor {vendor['vendor_name']}: {delete_response.text}")
    except Exception as e:
        print(f"Error cleaning vendors: {e}")
    
    print("🧹 Cleanup completed!")

if __name__ == "__main__":
    cleanup_all_data()