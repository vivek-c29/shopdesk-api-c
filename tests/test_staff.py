from datetime import date

import pytest

from shopdesk.service import BadRequest, Conflict, Forbidden, NotFound


def test_staff_create_products(service, staff_token):
    created = service.create_product(staff_token, "pen-4", "Gel pen", 250, stock=40)

    assert created["sku"] == "PEN-4"
    assert created["price"] == "$2.50"
    assert [p["sku"] for p in service.list_products(staff_token)] == ["PEN-4"]


def test_customers_cannot_manage_the_catalogue(service, alice_token, products):
    with pytest.raises(Forbidden):
        service.create_product(alice_token, "PEN-4", "Gel pen", 250)
    with pytest.raises(Forbidden):
        service.set_price(alice_token, products["mug"].id, 1)


def test_duplicate_sku_is_a_conflict(service, staff_token, products):
    with pytest.raises(Conflict):
        service.create_product(staff_token, "mug-01", "Another mug", 900)


def test_invalid_price_is_a_bad_request(service, staff_token, products):
    with pytest.raises(BadRequest):
        service.set_price(staff_token, products["mug"].id, -100)


def test_receive_stock(service, staff_token, products):
    result = service.receive_stock(staff_token, products["cap"].id, 12)

    assert result == {"product_id": products["cap"].id, "stock": 15}
    with pytest.raises(NotFound):
        service.receive_stock(staff_token, 999, 1)


def test_deleting_a_product_keeps_order_history(service, alice_token, staff_token, products):
    order = service.place_order(alice_token, [{"product_id": products["tee"].id, "quantity": 1}])
    service.delete_product(staff_token, products["tee"].id)

    history = service.get_order(alice_token, order["id"])
    assert history["items"][0]["name"] == "Logo t-shirt"
    with pytest.raises(NotFound):
        service.delete_product(staff_token, products["tee"].id)


def test_duplicate_discount_code_is_a_conflict(service, staff_token):
    service.create_discount_code(staff_token, "SPRING", 5, date(2027, 4, 30), max_uses=10)

    with pytest.raises(Conflict):
        service.create_discount_code(staff_token, "spring", 10, date(2027, 4, 30), max_uses=10)
