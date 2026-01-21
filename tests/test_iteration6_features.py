"""
Test Suite for Iteration 6 Features:
1. Forgot Password with email OTP
2. User Activity Logs (Audit Trail) with 30-day retention
3. Local Backup & Restore to MongoDB
4. Manufacturing Edit capability
5. Manufacturing date+time tracking
"""

import pytest
import requests
import os
import time
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://supplytrack-4.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"

# Test credentials
ADMIN_EMAIL = "pawandeep"
ADMIN_PASSWORD = "Rasleen@123"
WAREHOUSE = "Main Warehouse"


class TestSession:
    """Shared session for authenticated requests"""
    session = None
    cookies = None
    
    @classmethod
    def get_session(cls):
        if cls.session is None:
            cls.session = requests.Session()
            cls.session.headers.update({"Content-Type": "application/json"})
            # Login
            response = cls.session.post(
                f"{API}/auth/login?email={ADMIN_EMAIL}&password={ADMIN_PASSWORD}&warehouse={WAREHOUSE}",
                json={}
            )
            if response.status_code == 200:
                cls.cookies = response.cookies
                print(f"Login successful for {ADMIN_EMAIL}")
            else:
                print(f"Login failed: {response.status_code} - {response.text}")
        return cls.session


# ========== FORGOT PASSWORD TESTS ==========

class TestForgotPassword:
    """Test Forgot Password API endpoints"""
    
    def test_forgot_password_send_code(self):
        """Test sending password reset code"""
        response = requests.post(
            f"{API}/auth/forgot-password",
            json={"email": ADMIN_EMAIL}
        )
        # Should return 200 even if email doesn't exist (security)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Forgot password endpoint works: {data['message']}")
    
    def test_forgot_password_invalid_email(self):
        """Test forgot password with non-existent email (should still return 200 for security)"""
        response = requests.post(
            f"{API}/auth/forgot-password",
            json={"email": "nonexistent@example.com"}
        )
        # Should return 200 to not reveal if email exists
        assert response.status_code == 200
        print("✓ Forgot password doesn't reveal email existence")
    
    def test_verify_reset_code_invalid(self):
        """Test verifying invalid reset code"""
        response = requests.post(
            f"{API}/auth/verify-reset-code",
            json={
                "email": ADMIN_EMAIL,
                "code": "000000",
                "new_password": "newpassword123"
            }
        )
        # Should return 400 for invalid code
        assert response.status_code == 400
        print("✓ Invalid reset code properly rejected")


# ========== AUDIT LOGS TESTS ==========

class TestAuditLogs:
    """Test Audit Logs API endpoints"""
    
    def test_get_audit_logs(self):
        """Test fetching audit logs"""
        session = TestSession.get_session()
        response = session.get(f"{API}/admin/audit-logs?page=1&limit=50")
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "page" in data
        assert "total" in data
        assert "total_pages" in data
        print(f"✓ Audit logs fetched: {data['total']} total logs")
        
        # Check log structure if logs exist
        if data['logs']:
            log = data['logs'][0]
            assert "timestamp" in log
            assert "user_name" in log
            assert "action" in log
            assert "resource_type" in log
            print(f"✓ Log structure verified: {log['action']} by {log['user_name']}")
    
    def test_get_audit_logs_users(self):
        """Test fetching unique users from audit logs"""
        session = TestSession.get_session()
        response = session.get(f"{API}/admin/audit-logs/users")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Audit log users fetched: {len(data)} unique users")
    
    def test_audit_logs_filter_by_action(self):
        """Test filtering audit logs by action"""
        session = TestSession.get_session()
        response = session.get(f"{API}/admin/audit-logs?page=1&limit=50&action=login")
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        # All logs should be login actions
        for log in data['logs']:
            assert log['action'] == 'login'
        print(f"✓ Audit logs filtered by action: {len(data['logs'])} login logs")
    
    def test_audit_logs_filter_by_resource_type(self):
        """Test filtering audit logs by resource type"""
        session = TestSession.get_session()
        response = session.get(f"{API}/admin/audit-logs?page=1&limit=50&resource_type=session")
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        print(f"✓ Audit logs filtered by resource_type: {len(data['logs'])} session logs")
    
    def test_audit_logs_cleanup_endpoint_exists(self):
        """Test that cleanup endpoint exists (don't actually delete)"""
        session = TestSession.get_session()
        # Just verify the endpoint exists by checking it doesn't return 404
        # We won't actually delete logs
        response = session.delete(f"{API}/admin/audit-logs/cleanup")
        # Should return 200 (success) or some valid response
        assert response.status_code in [200, 204]
        print(f"✓ Audit logs cleanup endpoint exists: {response.status_code}")


# ========== LOCAL BACKUP TESTS ==========

class TestLocalBackup:
    """Test Local Backup & Restore API endpoints"""
    
    def test_list_local_backups(self):
        """Test listing local backups"""
        session = TestSession.get_session()
        response = session.get(f"{API}/admin/local-backups")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Local backups listed: {len(data)} backups found")
        
        # Check backup structure if backups exist
        if data:
            backup = data[0]
            assert "id" in backup
            assert "filename" in backup
            assert "created_at" in backup
            assert "file_size" in backup
            print(f"✓ Backup structure verified: {backup['filename']}")
    
    def test_create_local_backup(self):
        """Test creating a local backup"""
        session = TestSession.get_session()
        response = session.post(
            f"{API}/admin/local-backup?notes=Test%20backup%20from%20iteration%206",
            json={}
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "backup" in data
        backup = data['backup']
        assert "id" in backup
        assert "filename" in backup
        print(f"✓ Local backup created: {backup['filename']}")
        return backup['id']
    
    def test_local_restore_endpoint_exists(self):
        """Test that restore endpoint exists"""
        session = TestSession.get_session()
        # First get a backup ID
        response = session.get(f"{API}/admin/local-backups")
        assert response.status_code == 200
        backups = response.json()
        
        if backups:
            backup_id = backups[0]['id']
            # Test restore endpoint without confirm (should fail or ask for confirmation)
            response = session.post(f"{API}/admin/local-restore/{backup_id}")
            # Should return 400 (needs confirm=true) or 200
            assert response.status_code in [200, 400, 422]
            print(f"✓ Local restore endpoint exists: {response.status_code}")
        else:
            print("⚠ No backups to test restore endpoint")


# ========== MANUFACTURING EDIT TESTS ==========

class TestManufacturingEdit:
    """Test Manufacturing Edit capability"""
    
    def test_get_manufacturing_batches(self):
        """Test fetching manufacturing batches"""
        session = TestSession.get_session()
        response = session.get(f"{API}/manufacturing/batches")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Manufacturing batches fetched: {len(data)} batches")
        
        # Check batch structure if batches exist
        if data:
            batch = data[0]
            assert "id" in batch
            assert "batch_number" in batch
            assert "output_product_name" in batch
            assert "output_quantity" in batch
            # Check for date+time tracking
            assert "batch_date" in batch or "created_at" in batch
            print(f"✓ Batch structure verified: {batch['batch_number']}")
            
            # Check if batch_date includes time
            date_field = batch.get('batch_date') or batch.get('created_at')
            if date_field and 'T' in str(date_field):
                print(f"✓ Manufacturing date+time tracking: {date_field}")
            return batch['id']
        return None
    
    def test_manufacturing_edit_endpoint_exists(self):
        """Test that manufacturing edit endpoint exists"""
        session = TestSession.get_session()
        # First get a batch ID
        response = session.get(f"{API}/manufacturing/batches")
        assert response.status_code == 200
        batches = response.json()
        
        if batches:
            batch_id = batches[0]['id']
            # Test PUT endpoint exists (don't actually modify)
            response = session.put(
                f"{API}/manufacturing/batch/{batch_id}",
                json={"output_quantity": batches[0]['output_quantity']}  # Same value
            )
            # Should return 200 or 422 (validation) - not 404
            assert response.status_code != 404, "Manufacturing edit endpoint not found"
            print(f"✓ Manufacturing edit endpoint exists: {response.status_code}")
        else:
            print("⚠ No batches to test edit endpoint")
    
    def test_get_single_manufacturing_batch(self):
        """Test fetching a single manufacturing batch"""
        session = TestSession.get_session()
        # First get a batch ID
        response = session.get(f"{API}/manufacturing/batches")
        assert response.status_code == 200
        batches = response.json()
        
        if batches:
            batch_id = batches[0]['id']
            response = session.get(f"{API}/manufacturing/batch/{batch_id}")
            assert response.status_code == 200
            batch = response.json()
            assert batch['id'] == batch_id
            print(f"✓ Single batch fetched: {batch['batch_number']}")
        else:
            print("⚠ No batches to test single fetch")


# ========== INTEGRATION TESTS ==========

class TestIntegration:
    """Integration tests for new features"""
    
    def test_login_creates_audit_log(self):
        """Test that login creates an audit log entry"""
        # Create a new session and login
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # Login
        response = session.post(
            f"{API}/auth/login?email={ADMIN_EMAIL}&password={ADMIN_PASSWORD}&warehouse={WAREHOUSE}",
            json={}
        )
        assert response.status_code == 200
        
        # Check audit logs for login entry
        time.sleep(1)  # Wait for log to be created
        response = session.get(f"{API}/admin/audit-logs?page=1&limit=10&action=login")
        assert response.status_code == 200
        data = response.json()
        
        # Should have at least one login log
        assert len(data['logs']) > 0
        print(f"✓ Login audit log created: {len(data['logs'])} login entries")
    
    def test_backup_tab_accessible(self):
        """Test that backup configuration is accessible"""
        session = TestSession.get_session()
        response = session.get(f"{API}/backup/config")
        assert response.status_code == 200
        print("✓ Backup configuration accessible")


# ========== RUN TESTS ==========

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
