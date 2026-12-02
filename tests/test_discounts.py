from datetime import date

import pytest

from shopdesk import discounts

TODAY = date(2026, 11, 2)


@pytest.fixture
def code(conn):
    return discounts.create_code(
        conn, "autumn10", 10, expires_on=date(2026, 11, 30), max_uses=50, min_subtotal_cents=2000
    )


def test_valid_code(code):
    assert discounts.check_code(code, 2500, TODAY) is True


def test_code_is_still_valid_on_its_expiry_date(code):
    assert discounts.check_code(code, 2500, date(2026, 11, 30)) is True


def test_expired_code(code):
    assert discounts.check_code(code, 2500, date(2026, 12, 1)) is False


def test_order_below_minimum(code):
    assert discounts.check_code(code, 1999, TODAY) is False


def test_unknown_code():
    assert discounts.check_code(None, 2500, TODAY) is False


def test_deactivated_code(conn, code):
    discounts.deactivate(conn, "AUTUMN10")

    assert discounts.check_code(discounts.find_code(conn, "autumn10"), 2500, TODAY) is False


def test_codes_are_case_and_space_insensitive(conn, code):
    assert discounts.find_code(conn, "  Autumn10 ") == code


def test_discount_rounds_down_to_the_cent(code):
    assert discounts.discount_amount(code, 2599) == 259


def test_record_use_counts_redemptions(conn, code):
    discounts.record_use(conn, code.id)
    discounts.record_use(conn, code.id)

    assert discounts.find_code(conn, "AUTUMN10").times_used == 2


@pytest.mark.parametrize("percent, uses", [(0, 5), (101, 5), (10, 0)])
def test_create_code_validates_input(conn, percent, uses):
    with pytest.raises(ValueError):
        discounts.create_code(conn, "BAD", percent, date(2026, 12, 31), uses)
