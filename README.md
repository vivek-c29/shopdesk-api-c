# shopdesk

Back-end for a small online shop: products and stock, customer orders,
discount codes and staff tools. It is a plain Python package on top of
SQLite. The HTTP layer lives elsewhere and calls `ShopService`.

## Layout

| Module | What it does |
|---|---|
| `shopdesk/db.py` | Connection setup, schema, `utcnow()` |
| `shopdesk/auth.py` | Customer and staff accounts, API tokens (stored hashed, 30-day lifetime) |
| `shopdesk/catalog.py` | Products and prices |
| `shopdesk/inventory.py` | Stock levels |
| `shopdesk/discounts.py` | Percentage discount codes |
| `shopdesk/orders.py` | Checkout and order history |
| `shopdesk/service.py` | `ShopService`: request-level API with authentication and permission checks |

## Conventions

- Money is stored as integer cents. Use `catalog.format_cents` for display.
- Timestamps are stored as ISO 8601 strings in UTC.
- Module functions leave committing to the caller. `orders.place_order` is the
  exception: it runs in its own transaction.
- `ShopService` holds one connection for its lifetime. Its methods raise
  `BadRequest`, `Unauthorized`, `Forbidden`, `NotFound` or `Conflict`, which the
  HTTP layer maps to status codes.
- The clock is injectable (`ShopService(conn, now=...)`) so tests never depend on
  the real time.

## Development

Requires Python 3.11 or newer. No runtime dependencies.

```
python -m pip install -r requirements-dev.txt
python -m pytest -q
```
