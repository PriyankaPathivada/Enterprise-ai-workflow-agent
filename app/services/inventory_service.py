from app.database.db import get_connection


def check_inventory(asset_type, quantity):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT available_quantity, unit_price
        FROM asset_inventory
        WHERE LOWER(asset_type) = LOWER(%s)
    """, (asset_type,))

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    if result is None:
        return {
            "asset_type": asset_type,
            "message": "Asset not found"
        }

    available_quantity, unit_price = result

    total_cost = unit_price * quantity

    return {
        "asset_type": asset_type,
        "requested_quantity": quantity,
        "available_quantity": available_quantity,
        "unit_price": float(unit_price),
        "total_cost": float(total_cost),
        "is_available": available_quantity >= quantity
    }