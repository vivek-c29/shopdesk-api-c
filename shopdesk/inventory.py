"""Stock levels."""

import sqlite3


class OutOfStock(Exception):
    def __init__(self, product_id: int, requested: int):
        super().__init__(f"not enough stock for product {product_id} (requested {requested})")
        self.product_id = product_id
        self.requested = requested


def stock_level(conn: sqlite3.Connection, product_id: int) -> int:
    row = conn.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise LookupError(f"no product with id {product_id}")
    return row["stock"]


def reserve(conn: sqlite3.Connection, product_id: int, quantity: int) -> None:
    """Take quantity units out of stock, or raise OutOfStock if there aren't enough."""
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    cur = conn.execute(
        "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
        (quantity, product_id, quantity),
    )
    if cur.rowcount == 0:
        raise OutOfStock(product_id, quantity)


def release(conn: sqlite3.Connection, product_id: int, quantity: int) -> None:
    """Put quantity units back into stock (deliveries, returns)."""
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    conn.execute(
        "UPDATE products SET stock = stock + ? WHERE id = ?", (quantity, product_id)
    )
