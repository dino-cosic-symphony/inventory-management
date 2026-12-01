"""
Tests for task and purchase order API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_in_memory_state():
    """Restore the in-memory task and purchase order lists after each test.

    main.py holds references to these lists, so restore them in place
    (slice assignment) rather than rebinding.
    """
    tasks_snapshot = list(mock_data.tasks)
    po_snapshot = list(mock_data.purchase_orders)
    yield
    mock_data.tasks[:] = tasks_snapshot
    mock_data.purchase_orders[:] = po_snapshot


def _new_task(client, **overrides):
    payload = {"title": "Review Q4 stock", "priority": "high", "dueDate": "2025-12-05"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


def _po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Components",
        "quantity": 100,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-12-20",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


def _backlog_item_without_po(client):
    items = client.get("/api/backlog").json()
    return next(item for item in items if not item["has_purchase_order"])


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_all_tasks(self, client):
        """Test listing tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task returns it as pending with a string id."""
        response = _new_task(client)
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Review Q4 stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-12-05"
        assert task["status"] == "pending"
        # String ids keep API tasks distinct from the client's numeric mock task ids
        assert task["id"].startswith("task-")

    def test_created_task_listed_newest_first(self, client):
        """Test that the newest task is listed first."""
        first = _new_task(client, title="First").json()
        second = _new_task(client, title="Second").json()

        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert ids.index(second["id"]) < ids.index(first["id"])

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = _new_task(client, priority="urgent")
        assert response.status_code == 422

    def test_create_task_empty_title(self, client):
        """Test that an empty title is rejected."""
        response = _new_task(client, title="")
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling flips pending and completed."""
        task_id = _new_task(client).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it."""
        task_id = _new_task(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["id"] == task_id

        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task_id not in ids

    def test_task_ids_unique_after_delete(self, client):
        """Test that deleting a task does not cause id reuse."""
        first = _new_task(client).json()
        second = _new_task(client).json()
        client.delete(f"/api/tasks/{first['id']}")

        third = _new_task(client).json()
        assert third["id"] != second["id"]

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/task-999999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/task-999999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        item = _backlog_item_without_po(client)

        response = client.post("/api/purchase-orders", json=_po_payload(item["id"]))
        assert response.status_code == 201

        po = response.json()
        assert po["backlog_item_id"] == item["id"]
        assert po["supplier_name"] == "Acme Components"
        assert po["quantity"] == 100
        assert abs(po["unit_cost"] - 12.5) < 0.01
        assert po["status"] == "Pending"
        assert po["notes"] == "Rush order"
        assert "T" in po["created_date"]

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching the purchase order for a backlog item."""
        item = _backlog_item_without_po(client)
        created = client.post("/api/purchase-orders", json=_po_payload(item["id"])).json()

        response = client.get(f"/api/purchase-orders/{item['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_backlog_flag_set_after_purchase_order(self, client):
        """Test that the backlog reports has_purchase_order once a PO exists."""
        item = _backlog_item_without_po(client)
        client.post("/api/purchase-orders", json=_po_payload(item["id"]))

        backlog = client.get("/api/backlog").json()
        updated = next(b for b in backlog if b["id"] == item["id"])
        assert updated["has_purchase_order"] is True

    def test_duplicate_purchase_order_rejected(self, client):
        """Test that a second PO for the same backlog item is rejected."""
        item = _backlog_item_without_po(client)
        client.post("/api/purchase-orders", json=_po_payload(item["id"]))

        response = client.post("/api/purchase-orders", json=_po_payload(item["id"]))
        assert response.status_code == 400

    def test_purchase_order_unknown_backlog_item(self, client):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=_po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_purchase_order_invalid_quantity(self, client):
        """Test that a non-positive quantity is rejected."""
        item = _backlog_item_without_po(client)
        response = client.post("/api/purchase-orders", json=_po_payload(item["id"], quantity=0))
        assert response.status_code == 400

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a PO for a backlog item that has none."""
        item = _backlog_item_without_po(client)
        response = client.get(f"/api/purchase-orders/{item['id']}")
        assert response.status_code == 404
