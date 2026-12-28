from datetime import date, datetime
from typing import Any, cast

from mcp.server import MCPServer
from src.database.config import supabase

mcp = MCPServer("Customer_support_mcp")


def _as_dict_list(data: list[Any] | None) -> list[dict[str, Any]]:
    if not data:
        return []
    return [row for row in data if isinstance(row, dict)]



@mcp.tool()
def get_customer_by_name(name: str) -> dict:
    """Find a customer using their name."""

    if not name or not name.strip():
        return {"error": "Customer name cannot be empty"}

    response = (
        supabase.table("customers")
        .select("*")
        .ilike("name", name.strip())
        .limit(1)
        .execute()
    )

    if not response.data:
        return {
            "error": f"No customer found with name: {name}"
        }

    return response.data[0]

@mcp.tool()
def get_customer(customer_id: str) -> dict[str, Any]:
    response = (
        supabase.table("customers")
        .select("*")
        .eq("customer_id", customer_id)
        .limit(1)
        .execute()
    )

    rows = _as_dict_list(response.data)
    if not rows:
        return {"error": "Customer not found"}

    return rows[0]


@mcp.tool()
def get_customer_orders(customer_id: str) -> list[dict[str, Any]]:
    response = (
        supabase.table("orders")
        .select("order_id, product_name, amount, status, order_date")
        .eq("customer_id", customer_id)
        .order("order_date", desc=True)
        .execute()
    )

    return _as_dict_list(response.data)


# from datetime import date

@mcp.tool()
def check_refund_eligibility(order_id: str) -> dict:
    response = (
        supabase.table("orders")
        .select("*")
        .eq("order_id", order_id)
        .execute()
    )

    if not response.data:
        return {"error": f"Order {order_id} not found"}

    order = response.data[0]

    if order["status"].lower() != "delivered":
        return {
            "eligible": False,
            "reason": "Order has not been delivered."
        }

    delivery_date = date.fromisoformat(order["delivery_date"])
    days_since_delivery = (date.today() - delivery_date).days

    if days_since_delivery < 0:
        return {
            "eligible": False,
            "reason": "Delivery date is in the future."
        }

    return {
        "order_id": order_id,
        "delivery_date": order["delivery_date"],
        "days_since_delivery": days_since_delivery,
        "within_30_days": days_since_delivery <= 30,
        "message": (
            "Order is within the 30-day refund window. "
            "Product condition and proof of purchase still require verification."
            if days_since_delivery <= 30
            else "Order is outside the 30-day refund window."
        )
    }

if __name__ == "__main__":
    mcp.run()