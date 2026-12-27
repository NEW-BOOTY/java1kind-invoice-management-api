"""Copyright © Devin B. Royal. All Rights Reserved. — Invoice Management Acceptance Tests"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["API_KEY"] = "test-inv-mgmt"
os.environ["DB_PATH"] = "/tmp/test_invoice_mgmt.db"
if os.path.exists("/tmp/test_invoice_mgmt.db"): os.remove("/tmp/test_invoice_mgmt.db")
from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)
H = {"X-API-Key": "test-inv-mgmt", "X-Tenant-ID": "tenant-a"}
HB = {"X-API-Key": "test-inv-mgmt", "X-Tenant-ID": "tenant-b"}

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["domain"] == "invoice_management"

def test_requires_auth():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C1","invoice_number":"INV-001","issue_date":"2026-01-01","due_date":"2026-02-01"})
    assert r.status_code == 401

def test_create_invoice():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C1","invoice_number":"INV-001","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    assert r.status_code == 200
    assert "id" in r.json()

def test_get_invoice():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C2","invoice_number":"INV-002","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    inv_id = r.json()["id"]
    r2 = client.get("/api/v1/invoice-management/get-invoice", params={"id": inv_id}, headers=H)
    assert r2.status_code == 200

def test_get_missing_invoice():
    r = client.get("/api/v1/invoice-management/get-invoice", params={"id": "ghost"}, headers=H)
    assert r.status_code == 404

def test_send_invoice_state_transition():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C3","invoice_number":"INV-003","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    inv_id = r.json()["id"]
    r2 = client.post("/api/v1/invoice-management/send-invoice",
        json={"id": inv_id, "status": "sent"}, headers=H)
    assert r2.status_code == 200
    assert r2.json().get("status") == "sent"

def test_cancel_invoice():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C4","invoice_number":"INV-004","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    inv_id = r.json()["id"]
    r2 = client.post("/api/v1/invoice-management/cancel-invoice",
        json={"id": inv_id, "status": "cancelled"}, headers=H)
    assert r2.status_code == 200
    assert r2.json().get("status") == "cancelled"

def test_cancelled_invoice_is_terminal():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C5","invoice_number":"INV-005","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    inv_id = r.json()["id"]
    client.post("/api/v1/invoice-management/cancel-invoice",
        json={"id": inv_id, "status": "cancelled"}, headers=H)
    r2 = client.post("/api/v1/invoice-management/cancel-invoice",
        json={"id": inv_id, "status": "cancelled"}, headers=H)
    assert r2.status_code in (409, 422)

def test_tenant_isolation():
    r = client.post("/api/v1/invoice-management/create-invoice",
        json={"customer_id":"C6","invoice_number":"INV-006","issue_date":"2026-01-01","due_date":"2026-02-01"}, headers=H)
    inv_id = r.json()["id"]
    r2 = client.get("/api/v1/invoice-management/get-invoice", params={"id": inv_id}, headers=HB)
    assert r2.status_code == 404

def test_list_invoices():
    r = client.get("/api/v1/invoice-management/list-invoices", headers=H)
    assert r.status_code == 200

def test_compliance_reports_domain():
    r = client.get("/compliance")
    assert "invoice_management" in str(r.json())
    assert "FUNCTIONALLY_DISTINCT" in str(r.json())
