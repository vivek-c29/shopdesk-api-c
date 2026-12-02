import pytest

from shopdesk import catalog


def test_create_and_fetch_product(conn):
    product = catalog.create_product(conn, " lamp-9 ", "Desk lamp", 4500, stock=2)

    assert product.sku == "LAMP-9"
    assert catalog.get_product(conn, product.id) == product


def test_missing_product_is_none(conn):
    assert catalog.get_product(conn, 999) is None


def test_list_hides_inactive_products(conn, products):
    catalog.set_active(conn, products["cap"].id, False)

    names = [p.name for p in catalog.list_products(conn)]
    all_names = [p.name for p in catalog.list_products(conn, include_inactive=True)]

    assert names == ["Enamel mug", "Logo t-shirt"]
    assert "Canvas cap" in all_names


def test_set_price(conn, products):
    assert catalog.set_price(conn, products["mug"].id, 1350)
    assert catalog.get_product(conn, products["mug"].id).price_cents == 1350
    assert not catalog.set_price(conn, 999, 100)


@pytest.mark.parametrize("price, stock", [(-1, 0), (100, -5)])
def test_create_product_rejects_negative_values(conn, price, stock):
    with pytest.raises(ValueError):
        catalog.create_product(conn, "X-1", "Thing", price, stock=stock)


def test_delete_product(conn, products):
    assert catalog.delete_product(conn, products["tee"].id)
    assert catalog.get_product(conn, products["tee"].id) is None
    assert not catalog.delete_product(conn, products["tee"].id)


@pytest.mark.parametrize("cents, text", [
    (1999, "$19.99"),
    (5, "$0.05"),
    (0, "$0.00"),
    (123456, "$1,234.56"),
    (-250, "-$2.50"),
])
def test_format_cents(cents, text):
    assert catalog.format_cents(cents) == text
