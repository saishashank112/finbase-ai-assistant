"""Integration tests for secure signup, signin, session cookie/bearer, signout, and forgot-password."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_auth_app(tmp_path: Path):
    cfg = Settings(
        app_env="test",
        chroma_persist_dir=str(tmp_path / "chroma"),
        sqlite_db_path=str(tmp_path / "finbase.db"),
        processed_dir=str(tmp_path / "processed"),
        evaluation_dir=str(tmp_path / "eval"),
        gemini_api_key="",
        auto_ingest_if_empty=False,
    )
    return create_app(cfg)


def test_signup_signin_me_signout_and_duplicate_rejection(tmp_path: Path):
    app = _make_auth_app(tmp_path)
    with TestClient(app) as client:
        # Unauthenticated /me fails
        assert client.get("/api/v1/auth/me").status_code == 401

        # Password mismatch rejected
        bad_pw = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Asha Rao",
                "email": "asha@finbase.test",
                "password": "Password1",
                "confirm_password": "Password2",
                "terms_accepted": True,
            },
        )
        assert bad_pw.status_code == 400

        # Valid signup creates hashed user & session cookie
        ok = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Asha Rao",
                "email": "asha@finbase.test",
                "password": "Password1",
                "confirm_password": "Password1",
                "terms_accepted": True,
            },
        )
        assert ok.status_code == 201
        data = ok.json()
        assert data["user"]["email"] == "asha@finbase.test"
        assert "password" not in data["user"]
        assert "password_hash" not in data["user"]

        # Stored password hash is PBKDF2, never plaintext
        raw_user = app.state.container.store.get_user_by_email("asha@finbase.test")
        assert raw_user["password_hash"].startswith("pbkdf2_sha256$")
        assert raw_user["password_hash"] != "Password1"

        # Duplicate signup returns 409
        dup = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Asha Rao",
                "email": "ASHA@finbase.test",
                "password": "Password1",
                "confirm_password": "Password1",
                "terms_accepted": True,
            },
        )
        assert dup.status_code == 409

        # Cookie-based /me works
        me = client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["full_name"] == "Asha Rao"

        # Signout revokes session
        assert client.post("/api/v1/auth/signout").status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401

        # Invalid password rejected cleanly
        bad_login = client.post(
            "/api/v1/auth/signin",
            json={"email": "asha@finbase.test", "password": "WrongPassword1"},
        )
        assert bad_login.status_code == 401

        # Valid login returns Bearer token and works
        login = client.post(
            "/api/v1/auth/signin",
            json={"email": "asha@finbase.test", "password": "Password1", "remember_me": True},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        me_bearer = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert me_bearer.status_code == 200

        # Forgot-password explicitly reports not configured
        fp = client.post("/api/v1/auth/forgot-password", json={"email": "asha@finbase.test"})
        assert fp.status_code == 501


def test_cross_origin_prod_cors_cookies_expiry_and_bearer_priority(tmp_path: Path):
    cfg = Settings(
        app_env="production",
        cors_origins="https://finebaseassnextwave.vercel.app/, *",
        chroma_persist_dir=str(tmp_path / "chroma"),
        sqlite_db_path=str(tmp_path / "finbase.db"),
        processed_dir=str(tmp_path / "processed"),
        evaluation_dir=str(tmp_path / "eval"),
        gemini_api_key="",
        auto_ingest_if_empty=False,
    )
    assert cfg.cors_origin_list == ["https://finebaseassnextwave.vercel.app"]
    assert any("wildcard" in w.lower() for w in cfg.config_warnings())

    app = create_app(cfg)
    with TestClient(app) as client:
        # CORS preflight allows exact Vercel origin, credentials, and Authorization header
        preflight = client.options(
            "/api/v1/dashboard/summary",
            headers={
                "Origin": "https://finebaseassnextwave.vercel.app",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Authorization, Content-Type",
            },
        )
        assert preflight.status_code == 200
        assert (
            preflight.headers.get("access-control-allow-origin")
            == "https://finebaseassnextwave.vercel.app"
        )
        assert preflight.headers.get("access-control-allow-credentials") == "true"
        assert "authorization" in preflight.headers.get("access-control-allow-headers", "").lower()

        # Unrelated origin must not be echoed
        evil_preflight = client.options(
            "/api/v1/dashboard/summary",
            headers={
                "Origin": "https://evil.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert evil_preflight.headers.get("access-control-allow-origin") is None

        # Signup in production sets SameSite=None; Secure; HttpOnly cookie
        signup = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Prod User",
                "email": "prod@finbase.test",
                "password": "StrongPassword1",
                "confirm_password": "StrongPassword1",
                "terms_accepted": True,
            },
        )
        assert signup.status_code == 201
        set_cookie = signup.headers.get("set-cookie", "").lower()
        assert "samesite=none" in set_cookie
        assert "secure" in set_cookie
        assert "httponly" in set_cookie
        token = signup.json()["access_token"]

        # Dashboard summary succeeds with Bearer token even without cookies
        client.cookies.clear()
        dash_ok = client.get(
            "/api/v1/dashboard/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert dash_ok.status_code == 200
        assert dash_ok.json()["user"]["email"] == "prod@finbase.test"

        # Invalid Bearer token fails with 401 on /auth/me (while dashboard falls back to guest)
        bad_me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer totally-invalid-token"},
        )
        assert bad_me.status_code == 401
        dash_fallback = client.get(
            "/api/v1/dashboard/summary",
            headers={"Authorization": "Bearer totally-invalid-token"},
        )
        assert dash_fallback.status_code == 200
        assert dash_fallback.json()["user"]["user_id"] == "guest"

        # Expired session fails with 401 and is cleaned up
        from app.core.auth import hash_session_token

        with app.state.container.store._connect() as conn:
            conn.execute(
                "UPDATE auth_sessions SET expires_at = ? WHERE token_hash = ?",
                ("2020-01-01T00:00:00+00:00", hash_session_token(token)),
            )
        expired = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert expired.status_code == 401

        # Signout clears cookie with matching attributes
        signout = client.post("/api/v1/auth/signout")
        assert signout.status_code == 204
        clear_cookie = signout.headers.get("set-cookie", "").lower()
        assert "samesite=none" in clear_cookie
        assert "secure" in clear_cookie
