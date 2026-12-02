"""Product catalogue."""

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    id: int
    sku: str
    name: str
    price_cents: int
    stock: int
    active: bool


def _from_row(row: sqlite3.Row) -> Product:
    return Product(
        id=row["id"],
        sku=row["sku"],
        name=row["name"],
        price_cents=row["price_cents"],
        stock=row["stock"],
        active=bool(row["active"]),
    )


def format_cents(cents: int) -> str:
    """Format an amount in cents as dollars, e.g. 1999 -> '$19.99'."""
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rest:02d}"


def create_product(
    conn: sqlite3.Connection, sku: str, name: str, price_cents: int, stock: int = 0
) -> Product:
    sku = sku.strip().upper()
    name = name.strip()
    if not sku or not name:
        raise ValueError("sku and name are required")
    if price_cents < 0:
        raise ValueError("price cannot be negative")
    if stock < 0:
        raise ValueError("stock cannot be negative")
    cur = conn.execute(
        "INSERT INTO products (sku, name, price_cents, stock) VALUES (?, ?, ?, ?)",
        (sku, name, price_cents, stock),
    )
    return get_product(conn, cur.lastrowid)


def get_product(conn: sqlite3.Connection, product_id: int) -> Product | None:
    """Return the product with this id, or None if there is no such product."""
    row = conn.execute(
        "SELECT id, sku, name, price_cents, stock, active FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    return _from_row(row) if row else None


def list_products(conn: sqlite3.Connection, include_inactive: bool = False) -> list[Product]:
    sql = "SELECT id, sku, name, price_cents, stock, active FROM products"
    if not include_inactive:
        sql += " WHERE active = 1"
    sql += " ORDER BY name, id"
    return [_from_row(row) for row in conn.execute(sql)]


def set_price(conn: sqlite3.Connection, product_id: int, price_cents: int) -> bool:
    if price_cents < 0:
        raise ValueError("price cannot be negative")
    cur = conn.execute(
        "UPDATE products SET price_cents = ? WHERE id = ?", (price_cents, product_id)
    )
    return cur.rowcount == 1


def set_active(conn: sqlite3.Connection, product_id: int, active: bool) -> bool:
    cur = conn.execute(
        "UPDATE products SET active = ? WHERE id = ?", (1 if active else 0, product_id)
    )
    return cur.rowcount == 1


def delete_product(conn: sqlite3.Connection, product_id: int) -> bool:
    """Permanently remove a product.

    Past orders keep their own copy of the product name and the price paid,
    so order history is unaffected.
    """
    cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return cur.rowcount == 1
