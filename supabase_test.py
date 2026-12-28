
from src.database.config import supabase

try:
    print("Testing customers table...")

    response = (
        supabase.table("customers")
        .select("*")
        .limit(3)
        .execute()
    )

    print("CUSTOMERS:", response.data)

    print("\nTesting orders table...")

    response = (
        supabase.table("orders")
        .select("*")
        .limit(3)
        .execute()
    )

    print("ORDERS:", response.data)

except Exception as e:
    print("SUPABASE ERROR:", repr(e))
