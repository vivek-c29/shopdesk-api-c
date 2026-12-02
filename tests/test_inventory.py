import pytest

from shopdesk import inventory


def test_reserve_takes_units_out_of_stock(conn, products):
    inventory.reserve(conn, products["mug"].id, 4)

    assert inventory.stock_level(conn, products["mug"].id) == 6


def test_reserve_more_than_available_leaves_stock_alone(conn, products):
    with pytest.raises(inventory.OutOfStock):
        inventory.reserve(conn, products["cap"].id, 4)

    assert inventory.stock_level(conn, products["cap"].id) == 3


def test_reserve_rejects_non_positive_quantity(conn, products):
    with pytest.raises(ValueError):
        inventory.reserve(conn, products["mug"].id, 0)


def test_release_puts_units_back(conn, products):
    inventory.release(conn, products["tee"].id, 2)

    assert inventory.stock_level(conn, products["tee"].id) == 7


def test_stock_level_of_unknown_product(conn):
    with pytest.raises(LookupError):
        inventory.stock_level(conn, 999)
