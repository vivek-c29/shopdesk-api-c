from datetime import timedelta

import pytest

from shopdesk import auth


def test_token_identifies_its_user(conn, clock):
    user = auth.create_user(conn, " Dana@Example.com ", "Dana", now=clock())
    token = auth.issue_token(conn, user.id, now=clock())

    found = auth.authenticate(conn, token, now=clock())

    assert found.id == user.id
    assert found.email == "dana@example.com"
    assert not found.is_staff


def test_unknown_and_missing_tokens_are_rejected(conn, clock):
    with pytest.raises(auth.AuthError):
        auth.authenticate(conn, "not-a-real-token", now=clock())
    with pytest.raises(auth.AuthError):
        auth.authenticate(conn, "", now=clock())


def test_token_expires_after_its_lifetime(conn, clock):
    user = auth.create_user(conn, "eve@example.com", "Eve", now=clock())
    token = auth.issue_token(conn, user.id, now=clock())

    assert auth.authenticate(conn, token, now=clock() + timedelta(days=29)).id == user.id
    with pytest.raises(auth.AuthError):
        auth.authenticate(conn, token, now=clock() + auth.TOKEN_LIFETIME)


def test_only_the_token_hash_is_stored(conn, clock):
    user = auth.create_user(conn, "finn@example.com", "Finn", now=clock())
    token = auth.issue_token(conn, user.id, now=clock())

    stored = [row["token_hash"] for row in conn.execute("SELECT token_hash FROM api_tokens")]

    assert token not in stored
    assert auth.hash_token(token) in stored


def test_revoked_token_no_longer_works(conn, clock):
    user = auth.create_user(conn, "gail@example.com", "Gail", now=clock())
    token = auth.issue_token(conn, user.id, now=clock())

    assert auth.revoke_token(conn, token)
    with pytest.raises(auth.AuthError):
        auth.authenticate(conn, token, now=clock())


@pytest.mark.parametrize("email, name, role", [
    ("no-at-sign", "Hal", "customer"),
    ("hal@example.com", "  ", "customer"),
    ("hal@example.com", "Hal", "admin"),
])
def test_create_user_validates_input(conn, clock, email, name, role):
    with pytest.raises(ValueError):
        auth.create_user(conn, email, name, role, now=clock())
