import math
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel, Field
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, restock_orders, tasks

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: float
    lead_time_days: int

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

class RestockLine(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_cost: float
    line_total: float
    lead_time_days: int
    trend: str

class RestockRecommendation(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    lines: List[RestockLine]

class RestockOrderItemRequest(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(ge=0)
    items: List[RestockOrderItemRequest]

class RestockOrder(BaseModel):
    id: str
    order_number: str
    submitted_date: str
    items: List[RestockLine]
    total_value: float
    budget: float
    lead_time_days: int
    expected_delivery: str
    status: str

class Task(BaseModel):
    id: str
    title: str
    priority: str
    # camelCase to match the shape TasksModal.vue reads (task.dueDate)
    dueDate: str
    status: str

class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1)
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")
    dueDate: str

# Items whose demand is rising are restocked first, then flat, then falling demand.
TREND_PRIORITY = {"increasing": 0, "stable": 1, "decreasing": 2}

def build_restock_recommendation(budget: float) -> dict:
    """Pick forecast items to restock within the budget (priority greedy).

    The quantity to restock is the forecast demand gap (forecasted - current).
    Candidates are ranked by trend, then by the cost of closing the gap, largest first,
    so the most important and most expensive shortfalls claim budget first.
    Whole lines are added while they fit. The first line that does not fit is
    partially filled with as many units as the remaining budget buys, then we stop,
    so lower-ranked items never jump ahead of a higher-ranked one.
    """
    candidates = []
    for forecast in demand_forecasts:
        gap = forecast["forecasted_demand"] - forecast["current_demand"]
        if gap <= 0:
            continue
        candidates.append((forecast, gap))

    candidates.sort(key=lambda c: (
        TREND_PRIORITY.get(c[0]["trend"].lower(), len(TREND_PRIORITY)),
        -(c[1] * c[0]["unit_cost"]),
    ))

    lines = []
    remaining = budget
    for forecast, gap in candidates:
        unit_cost = forecast["unit_cost"]
        quantity = min(gap, math.floor(remaining / unit_cost))
        if quantity < 1:
            break
        line_total = round(quantity * unit_cost, 2)
        remaining = round(remaining - line_total, 2)
        lines.append({
            "sku": forecast["item_sku"],
            "name": forecast["item_name"],
            "quantity": quantity,
            "unit_cost": unit_cost,
            "line_total": line_total,
            "lead_time_days": forecast["lead_time_days"],
            "trend": forecast["trend"],
        })
        if quantity < gap:
            # Partially filled line means the budget is exhausted.
            break

    total_cost = round(sum(line["line_total"] for line in lines), 2)
    return {
        "budget": budget,
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "lines": lines,
    }

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = Query(..., ge=0)):
    """Recommend forecast items to restock within the given budget"""
    return build_restock_recommendation(budget)

@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restock_orders():
    """List submitted restocking orders, newest first"""
    # Orders are appended as they are submitted, so reversing gives newest first
    # without relying on second-resolution timestamps to break ties.
    return list(reversed(restock_orders))

@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order for the lines the user kept selected"""
    # Re-price every line from the forecast data so client-sent prices are never trusted.
    # The client sends the exact lines it displayed (after deselecting some), so we
    # validate them rather than re-running the greedy pick, which could change quantities.
    forecasts_by_sku = {f["item_sku"]: f for f in demand_forecasts}
    if not request.items:
        raise HTTPException(status_code=400, detail="Order has no items")
    if len({item.sku for item in request.items}) != len(request.items):
        raise HTTPException(status_code=400, detail="Duplicate SKU in order")

    lines = []
    for item in request.items:
        forecast = forecasts_by_sku.get(item.sku)
        if not forecast:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {item.sku}")
        gap = forecast["forecasted_demand"] - forecast["current_demand"]
        if item.quantity > gap:
            raise HTTPException(status_code=400, detail=f"Quantity for {item.sku} exceeds forecast demand gap of {max(gap, 0)}")
        lines.append({
            "sku": forecast["item_sku"],
            "name": forecast["item_name"],
            "quantity": item.quantity,
            "unit_cost": forecast["unit_cost"],
            "line_total": round(item.quantity * forecast["unit_cost"], 2),
            "lead_time_days": forecast["lead_time_days"],
            "trend": forecast["trend"],
        })

    total_value = round(sum(line["line_total"] for line in lines), 2)
    if total_value > request.budget:
        raise HTTPException(status_code=400, detail="Order total exceeds budget")

    submitted = datetime.now().replace(microsecond=0)
    # Items ship together, so the order arrives when its slowest line arrives.
    lead_time_days = max(line["lead_time_days"] for line in lines)
    sequence = len(restock_orders) + 1
    order = {
        "id": f"rst-{sequence}",
        "order_number": f"RST-{submitted.year}-{sequence:04d}",
        "submitted_date": submitted.isoformat(),
        "items": lines,
        "total_value": total_value,
        "budget": request.budget,
        "lead_time_days": lead_time_days,
        "expected_delivery": (submitted + timedelta(days=lead_time_days)).isoformat(),
        "status": "Submitted",
    }
    restock_orders.append(order)
    return order

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports (honours the global filter bar)"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    quarters = {}
    for order in filtered_orders:
        # Derive the quarter from the parsed YYYY-MM prefix instead of substring
        # matching on a hardcoded year, so other years are bucketed correctly.
        order_date = order.get('order_date') or ''
        try:
            year, month_num = int(order_date[:4]), int(order_date[5:7])
        except ValueError:
            continue
        if not 1 <= month_num <= 12:
            continue
        quarter = f"Q{(month_num - 1) // 3 + 1}-{year}"

        q = quarters.setdefault(quarter, {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0,
            'delivered_orders': 0,
            'avg_order_value': 0,
            'fulfillment_rate': 0,  # always present so the client never sees undefined
        })
        q['total_orders'] += 1
        q['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            q['delivered_orders'] += 1

    result = []
    for q in quarters.values():
        q['avg_order_value'] = round(q['total_revenue'] / q['total_orders'], 2)
        q['fulfillment_rate'] = round((q['delivered_orders'] / q['total_orders']) * 100, 1)
        result.append(q)

    # Sort chronologically (year, then quarter), not lexically on "Qn-YYYY"
    result.sort(key=lambda x: (x['quarter'][3:], x['quarter'][:2]))
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends (honours the global filter bar)"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    months = {}
    for order in filtered_orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        key = order_date[:7]  # YYYY-MM
        m = months.setdefault(key, {
            'month': key,
            'order_count': 0,
            'revenue': 0,
            'delivered_count': 0
        })
        m['order_count'] += 1
        m['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            m['delivered_count'] += 1

    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """List tasks created through the API, newest first"""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a pending task"""
    # String ids prefixed with "task-" so they can never collide with the
    # numeric ids of the built-in mock tasks the client merges in (useAuth.js).
    # Counter is derived from the max existing id, not len(), so ids stay unique after deletes.
    next_num = max((int(t["id"].split("-")[1]) for t in tasks), default=0) + 1
    task = {
        "id": f"task-{next_num}",
        "title": request.title.strip(),
        "priority": request.priority,
        "dueDate": request.dueDate,
        "status": "pending",
    }
    tasks.append(task)
    return task

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a purchase order for an inventory shortage (backlog item)"""
    if not any(b["id"] == request.backlog_item_id for b in backlog_items):
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    # One PO per shortage: the dashboard switches the button to "View PO" once one exists
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(status_code=400, detail="A purchase order already exists for this backlog item")
    if request.quantity <= 0 or request.unit_cost < 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive and unit cost non-negative")

    po = {
        "id": f"po-{len(purchase_orders) + 1}",
        "backlog_item_id": request.backlog_item_id,
        "supplier_name": request.supplier_name.strip(),
        "quantity": request.quantity,
        "unit_cost": request.unit_cost,
        "expected_delivery_date": request.expected_delivery_date,
        "status": "Pending",
        "created_date": datetime.now().replace(microsecond=0).isoformat(),
        "notes": request.notes,
    }
    purchase_orders.append(po)
    return po

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order raised for a backlog item"""
    po = next((po for po in purchase_orders if po["backlog_item_id"] == backlog_item_id), None)
    if not po:
        raise HTTPException(status_code=404, detail=f"No purchase order for backlog item {backlog_item_id}")
    return po

@app.delete("/api/tasks/{task_id}", response_model=Task)
def delete_task(task_id: str):
    """Delete a task"""
    index = next((i for i, t in enumerate(tasks) if t["id"] == task_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Task not found")
    removed = tasks.pop(index)
    return removed

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed"""
    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
