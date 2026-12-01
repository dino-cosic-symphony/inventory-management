"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_restock_orders():
    """Restore the in-memory restock order list after each test.

    main.py imports the list by name, so it is restored in place with slice
    assignment instead of being rebound.
    """
    snapshot = list(mock_data.restock_orders)
    yield
    mock_data.restock_orders[:] = snapshot


# Cost of closing every positive forecast gap, from demand_forecasts.json.
FULL_RESTOCK_COST = 11316.48
HUGE_BUDGET = 1_000_000


class TestDemandForecastCostFields:
    """The forecast data carries the fields restocking depends on."""

    def test_demand_forecasts_include_cost_and_lead_time(self, client):
        """Test every forecast has a positive unit_cost and lead_time_days."""
        response = client.get("/api/demand")
        assert response.status_code == 200
        for item in response.json():
            assert item["unit_cost"] > 0
            assert item["lead_time_days"] > 0


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_zero_budget_returns_no_lines(self, client):
        """Test a zero budget recommends nothing."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200
        data = response.json()
        assert data["lines"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_huge_budget_covers_every_positive_gap(self, client):
        """Test an unlimited budget restocks every item with growing demand, at full gap."""
        forecasts = client.get("/api/demand").json()
        expected = {
            f["item_sku"]: f["forecasted_demand"] - f["current_demand"]
            for f in forecasts
            if f["forecasted_demand"] > f["current_demand"]
        }

        data = client.get(f"/api/restocking/recommendations?budget={HUGE_BUDGET}").json()
        assert {line["sku"]: line["quantity"] for line in data["lines"]} == expected
        assert data["total_cost"] == pytest.approx(FULL_RESTOCK_COST)
        # MTR-304 has falling demand (forecast below current), so it is never restocked.
        assert "MTR-304" not in expected

    def test_increasing_trend_items_ranked_first(self, client):
        """Test increasing-trend lines come before stable ones, highest gap cost first."""
        data = client.get(f"/api/restocking/recommendations?budget={HUGE_BUDGET}").json()
        trends = [line["trend"] for line in data["lines"]]
        first_stable = trends.index("stable")
        assert all(t == "increasing" for t in trends[:first_stable])
        assert all(t == "stable" for t in trends[first_stable:])
        assert [line["sku"] for line in data["lines"][:3]] == ["WDG-001", "FLT-405", "GSK-203"]

    @pytest.mark.parametrize("budget", [1, 50, 999.99, 5000, 7000, 11000, FULL_RESTOCK_COST])
    def test_total_never_exceeds_budget(self, client, budget):
        """Test the recommended total stays within the budget and line math is consistent."""
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        assert data["total_cost"] <= budget
        assert data["remaining_budget"] == pytest.approx(budget - data["total_cost"])
        for line in data["lines"]:
            assert line["quantity"] >= 1
            assert line["line_total"] == pytest.approx(line["quantity"] * line["unit_cost"])

    def test_boundary_line_is_partially_filled(self, client):
        """Test the first line that does not fit is filled with as many units as remain affordable."""
        # WDG-001 costs 150 x 42.50 = 6375; the remaining 625 buys 33 FLT-405 at 18.40.
        data = client.get("/api/restocking/recommendations?budget=7000").json()
        assert [(line["sku"], line["quantity"]) for line in data["lines"]] == [
            ("WDG-001", 150),
            ("FLT-405", 33),
        ]
        assert data["total_cost"] == pytest.approx(6982.2)

    def test_negative_budget_rejected(self, client):
        """Test a negative budget fails validation."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 422

    def test_missing_budget_rejected(self, client):
        """Test the budget parameter is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422


class TestRestockOrders:
    """Test suite for POST/GET /api/restocking/orders."""

    def test_list_orders_starts_empty(self, client):
        """Test no restock orders exist before any are submitted."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_order(self, client):
        """Test submitting an order returns 201 with lead time from its slowest line."""
        payload = {
            "budget": 5000,
            "items": [{"sku": "FLT-405", "quantity": 150}, {"sku": "GSK-203", "quantity": 100}],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_value"] == pytest.approx(150 * 18.4 + 100 * 15.75)
        assert order["budget"] == 5000
        # FLT-405 ships in 5 days, GSK-203 in 7: the order arrives with the slower line.
        assert order["lead_time_days"] == 7
        submitted = datetime.fromisoformat(order["submitted_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - submitted == timedelta(days=7)

    def test_created_order_is_listed_newest_first(self, client):
        """Test submitted orders appear in the list, newest first."""
        first = client.post(
            "/api/restocking/orders", json={"budget": 100, "items": [{"sku": "PSU-501", "quantity": 2}]}
        ).json()
        second = client.post(
            "/api/restocking/orders", json={"budget": 200, "items": [{"sku": "CTL-330", "quantity": 1}]}
        ).json()

        orders = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in orders] == [second["id"], first["id"]]

    def test_server_reprices_lines(self, client):
        """Test client-sent prices are ignored and lines are priced from forecast data."""
        payload = {
            "budget": 1000,
            "items": [{"sku": "WDG-001", "quantity": 10, "unit_cost": 0.01, "line_total": 0.1}],
        }
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == 42.5
        assert order["total_value"] == pytest.approx(425.0)

    def test_empty_items_rejected(self, client):
        """Test an order without items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_unknown_sku_rejected(self, client):
        """Test an unknown SKU is rejected."""
        response = client.post(
            "/api/restocking/orders", json={"budget": 1000, "items": [{"sku": "NOPE-000", "quantity": 1}]}
        )
        assert response.status_code == 400
        assert "NOPE-000" in response.json()["detail"]

    def test_over_budget_rejected(self, client):
        """Test an order whose total exceeds the budget is rejected and not stored."""
        response = client.post(
            "/api/restocking/orders", json={"budget": 100, "items": [{"sku": "WDG-001", "quantity": 10}]}
        )
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_quantity_above_demand_gap_rejected(self, client):
        """Test ordering more than the forecast gap is rejected."""
        # WDG-001 gap is 450 - 300 = 150.
        response = client.post(
            "/api/restocking/orders", json={"budget": HUGE_BUDGET, "items": [{"sku": "WDG-001", "quantity": 151}]}
        )
        assert response.status_code == 400

    def test_decreasing_demand_item_rejected(self, client):
        """Test an item with falling demand (no gap) cannot be ordered."""
        response = client.post(
            "/api/restocking/orders", json={"budget": HUGE_BUDGET, "items": [{"sku": "MTR-304", "quantity": 1}]}
        )
        assert response.status_code == 400

    def test_duplicate_sku_rejected(self, client):
        """Test the same SKU cannot appear twice in one order."""
        payload = {
            "budget": HUGE_BUDGET,
            "items": [{"sku": "WDG-001", "quantity": 1}, {"sku": "WDG-001", "quantity": 1}],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_rejected(self, client, quantity):
        """Test quantities must be positive."""
        response = client.post(
            "/api/restocking/orders", json={"budget": 1000, "items": [{"sku": "WDG-001", "quantity": quantity}]}
        )
        assert response.status_code == 422
