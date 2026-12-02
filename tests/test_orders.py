from datetime import date

import pytest

from shopdesk import discounts, inventory
from shopdesk.service import BadRequest, Conflict, Forbidden, NotFound, Unauthorized


def item(product, quantity=1):
    return {"product_id": product.id, "quantity": quantity}


def test_place_order_reserves_stock_and_totals(service, conn, alice_token, products):
    order = service.place_order(alice_token, [item(products["mug"], 2), item(products["tee"])])

    assert order["status"] == "pending"
    assert order["subtotal_cents"] == 2 * 1200 + 2500
    assert order["total_cents"] == order["subtotal_cents"]
    assert [i["name"] for i in order["items"]] == ["Enamel mug", "Logo t-shirt"]
    assert inventory.stock_level(conn, products["mug"].id) == 8
    assert inventory.stock_level(conn, products["tee"].id) == 4


def test_place_order_with_discount_code(service, conn, alice_token, staff_token, products):
    service.create_discount_code(staff_token, "WELCOME15", 15, date(2026, 12, 31), max_uses=100)

    order = service.place_order(alice_token, [item(products["tee"], 2)], discount_code="welcome15")

    assert order["discount_code"] == "WELCOME15"
    assert order["discount_cents"] == 750
    assert order["total_cents"] == 4250
    assert discounts.find_code(conn, "WELCOME15").times_used == 1


def test_failed_checkout_leaves_stock_unchanged(service, conn, alice_token, products):
    with pytest.raises(BadRequest):
        service.place_order(alice_token, [item(products["mug"], 2), item(products["cap"], 5)])

    assert inventory.stock_level(conn, products["mug"].id) == 10
    assert inventory.stock_level(conn, products["cap"].id) == 3
    assert service.my_orders(alice_token) == []


def test_inactive_product_cannot_be_ordered(service, alice_token, staff_token, products):
    service.set_active(staff_token, products["cap"].id, False)

    with pytest.raises(BadRequest):
        service.place_order(alice_token, [item(products["cap"])])


@pytest.mark.parametrize("bad_items", [[], [{"quantity": 1}], [{"product_id": 1, "quantity": 0}]])
def test_malformed_items_are_rejected(service, alice_token, products, bad_items):
    with pytest.raises(BadRequest):
        service.place_order(alice_token, bad_items)


def test_my_orders_lists_own_orders_newest_first(service, clock, alice_token, bob_token, products):
    first = service.place_order(alice_token, [item(products["mug"])])
    clock.advance(hours=2)
    second = service.place_order(alice_token, [item(products["tee"])])
    service.place_order(bob_token, [item(products["cap"])])

    assert [o["id"] for o in service.my_orders(alice_token)] == [second["id"], first["id"]]


def test_customers_cannot_see_each_others_orders(service, alice_token, bob_token, products):
    order = service.place_order(alice_token, [item(products["mug"])])

    assert service.get_order(alice_token, order["id"])["id"] == order["id"]
    with pytest.raises(NotFound):
        service.get_order(bob_token, order["id"])


def test_order_keeps_the_price_paid(service, alice_token, staff_token, products):
    order = service.place_order(alice_token, [item(products["mug"])])
    service.set_price(staff_token, products["mug"].id, 1500)

    assert service.get_order(alice_token, order["id"])["items"][0]["unit_price_cents"] == 1200


def test_staff_ship_pending_orders(service, alice_token, staff_token, products):
    order = service.place_order(alice_token, [item(products["mug"])])

    with pytest.raises(Forbidden):
        service.ship_order(alice_token, order["id"])
    assert service.ship_order(staff_token, order["id"])["status"] == "shipped"
    with pytest.raises(Conflict):
        service.ship_order(staff_token, order["id"])


def test_requests_need_a_valid_token(service, products):
    with pytest.raises(Unauthorized):
        service.my_orders("expired-or-made-up")
