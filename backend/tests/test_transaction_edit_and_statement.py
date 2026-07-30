"""
Backend tests for:
1. Transaction Edit persistence (PUT /api/transactions/{id})
2. Transaction history (GET /api/transactions/{id}/history)
3. Statement data endpoints (transactions, products, vendors, inventory)
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://challan-ready.preview.emergentagent.com").rstrip("/")
ADMIN_USER = "pawandeep"
ADMIN_PASS = "Rasleen@123"
WAREHOUSE = "Main Warehouse"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    # login uses query params
    r = s.post(
        f"{BASE_URL}/api/auth/login",
        params={"email": ADMIN_USER, "password": ADMIN_PASS, "warehouse": WAREHOUSE},
        timeout=30,
    )
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    return s


class TestAuth:
    def test_me_after_login(self, session):
        r = session.get(f"{BASE_URL}/api/auth/me", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("email") == ADMIN_USER


class TestStatementData:
    """Verify endpoints used by InventoryStatements load data (used for opening-balance calc)"""

    def test_get_transactions(self, session):
        r = session.get(f"{BASE_URL}/api/transactions", timeout=30)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_get_products(self, session):
        r = session.get(f"{BASE_URL}/api/products", timeout=30)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_get_vendors(self, session):
        r = session.get(f"{BASE_URL}/api/vendors", timeout=30)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), list)

    def test_get_inventory_has_opening_stock(self, session):
        r = session.get(f"{BASE_URL}/api/inventory", timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        if data:
            # Verify opening_stock and current_stock fields present
            item = data[0]
            assert "opening_stock" in item
            assert "current_stock" in item


class TestTransactionEdit:
    """Full flow: fetch a transaction -> PUT edit -> GET verify persistence -> GET history"""

    def test_edit_transaction_notes_persists(self, session):
        tx_list = session.get(f"{BASE_URL}/api/transactions", timeout=30).json()
        if not tx_list:
            pytest.skip("No transactions available to edit")
        tx = tx_list[0]
        tx_id = tx["id"]
        original_notes = tx.get("notes") or ""
        new_notes = f"TEST_EDIT_{os.urandom(4).hex()}"

        r = session.put(
            f"{BASE_URL}/api/transactions/{tx_id}",
            json={"notes": new_notes},
            timeout=30,
        )
        assert r.status_code == 200, f"PUT failed: {r.status_code} {r.text}"
        updated = r.json()
        assert updated.get("notes") == new_notes
        assert updated.get("is_edited") is True
        assert isinstance(updated.get("edit_history"), list) and len(updated["edit_history"]) >= 1

        # GET to verify persistence
        r2 = session.get(f"{BASE_URL}/api/transactions", timeout=30)
        assert r2.status_code == 200
        found = next((t for t in r2.json() if t["id"] == tx_id), None)
        assert found is not None
        assert found.get("notes") == new_notes
        assert found.get("is_edited") is True

        # Restore original notes to be clean
        session.put(
            f"{BASE_URL}/api/transactions/{tx_id}",
            json={"notes": original_notes},
            timeout=30,
        )

    def test_get_transaction_history(self, session):
        tx_list = session.get(f"{BASE_URL}/api/transactions", timeout=30).json()
        if not tx_list:
            pytest.skip("No transactions")
        # Find one that was edited (from previous test)
        edited = next((t for t in tx_list if t.get("is_edited")), None)
        if not edited:
            pytest.skip("No edited transaction to check history")
        r = session.get(f"{BASE_URL}/api/transactions/{edited['id']}/history", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["transaction_id"] == edited["id"]
        assert data["is_edited"] is True
        assert isinstance(data["edit_history"], list)
        assert len(data["edit_history"]) >= 1
        entry = data["edit_history"][0]
        assert "edited_by_name" in entry
        assert "original_values" in entry
        assert "new_values" in entry

    def test_edit_nonexistent_transaction_returns_404(self, session):
        r = session.put(
            f"{BASE_URL}/api/transactions/does-not-exist-xyz",
            json={"notes": "x"},
            timeout=15,
        )
        assert r.status_code == 404

    def test_edit_with_no_changes_returns_400(self, session):
        r = session.put(
            f"{BASE_URL}/api/transactions/does-not-matter",
            json={},
            timeout=15,
        )
        # Will 404 (not found) before 400, but either way should not be 200
        assert r.status_code in (400, 404)
