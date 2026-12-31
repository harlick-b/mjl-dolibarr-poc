import asyncio
from pathlib import Path

import httpx

from AppMain.asgi import create_app


def test_staging_http_surface_serves_frontend_routes_without_capturing_api(
    monkeypatch, tmp_path: Path
):
    frontend = tmp_path / "dist"
    assets = frontend / "assets"
    assets.mkdir(parents=True)
    (frontend / "index.html").write_text(
        '<!doctype html><main id="staging-shell">SIGRE</main>'
    )
    (assets / "app-demo.js").write_text("window.SIGRE = true")
    monkeypatch.setenv("MJL_AUTH_MODE", "off")
    monkeypatch.setenv("MJL_FRONTEND_DIRECTORY", str(frontend))

    app = create_app(
        "postgresql+psycopg://unused:secret@127.0.0.1:1/absent",
    )
    app.state.auth = None

    async def requests():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            responses = (
                await client.get("/"),
                await client.get("/activities/activity-1"),
                await client.get("/assets/app-demo.js"),
                await client.get("/api/health/live"),
                await client.get("/api/not-a-route"),
                await client.head("/assets/app-demo.js"),
                await client.get("/docs"),
                await client.get("/redoc"),
                await client.get("/openapi.json"),
            )
        return responses

    root, deep_link, asset, live, missing_api, asset_head, docs, redoc, schema = (
        asyncio.run(requests())
    )

    assert root.status_code == 200
    assert root.headers["cache-control"] == "no-cache"
    assert root.headers["x-frame-options"] == "DENY"
    assert root.headers["referrer-policy"] == "no-referrer"
    assert root.headers["x-content-type-options"] == "nosniff"
    assert root.headers["permissions-policy"] == (
        "accelerometer=(), autoplay=(), camera=(), display-capture=(), "
        "encrypted-media=(), fullscreen=(), geolocation=(), gyroscope=(), "
        "magnetometer=(), microphone=(), payment=(), "
        "publickey-credentials-get=(), usb=()"
    )
    assert root.headers["content-security-policy"] == (
        "default-src 'self'; base-uri 'self'; object-src 'none'; "
        "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
        "font-src 'self'; connect-src 'self'; frame-src blob:; "
        "worker-src 'self'; manifest-src 'self'"
    )
    assert "strict-transport-security" not in root.headers
    assert deep_link.status_code == 200
    assert 'id="staging-shell"' in deep_link.text
    assert asset.text == "window.SIGRE = true"
    assert asset_head.status_code == 200
    assert asset_head.content == b""
    assert asset_head.headers["content-length"] == asset.headers["content-length"]
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert live.status_code == 200
    assert live.json() == {"status": "ok"}
    assert missing_api.status_code == 404
    assert missing_api.json() == {
        "code": "not_found",
        "message": "Ressource introuvable.",
    }
    for disabled_docs_page in (docs, redoc):
        assert disabled_docs_page.status_code == 200
        assert disabled_docs_page.headers["content-security-policy"]
        assert 'id="staging-shell"' in disabled_docs_page.text
        assert "swagger-ui" not in disabled_docs_page.text.lower()
        assert "redoc" not in disabled_docs_page.text.lower()
    assert schema.status_code == 200
    assert "/api/health/live" in schema.json()["paths"]


def test_https_staging_adds_transport_security_to_frontend_and_api(
    monkeypatch, tmp_path: Path
):
    frontend = tmp_path / "dist"
    frontend.mkdir()
    (frontend / "index.html").write_text('<main id="staging-shell">SIGRE</main>')
    monkeypatch.setenv("MJL_AUTH_MODE", "staging")
    monkeypatch.setenv("MJL_ENVIRONMENT", "demo-staging")
    monkeypatch.setenv("MJL_STAGING_ACK", "non-sensitive-demo-only")
    monkeypatch.setenv("MJL_AUTH_KEY", "b" * 64)
    monkeypatch.setenv("APP_BASE_URL", "https://mjl-demo.example.com")
    monkeypatch.setenv("RESEND_API_KEY", "resend-staging-secret")
    monkeypatch.setenv("EMAIL_FROM", "SIGRE Demo <demo@example.com>")
    monkeypatch.setenv("MJL_FRONTEND_DIRECTORY", str(frontend))

    app = create_app(
        "postgresql+psycopg://postgres:secret@pooler.example.com/postgres"
        "?sslmode=require"
    )
    app.state.auth = None

    async def requests():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="https://mjl-demo.example.com",
        ) as client:
            return await client.get("/"), await client.get("/api/health/live")

    root, live = asyncio.run(requests())

    for response in (root, live):
        assert response.headers["strict-transport-security"] == "max-age=31536000"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert "permissions-policy" in response.headers
    assert root.headers["content-security-policy"].endswith(
        "; upgrade-insecure-requests"
    )


def test_unexpected_api_failure_is_sanitized_and_keeps_security_headers(
    monkeypatch,
):
    monkeypatch.setenv("MJL_AUTH_MODE", "off")

    app = create_app(
        "postgresql+psycopg://unused:secret@127.0.0.1:1/absent",
    )
    app.state.auth = None

    async def fail():
        raise RuntimeError("private diagnostic")

    app.add_api_route("/api/failure", fail)

    async def request():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, raise_app_exceptions=False),
            base_url="http://testserver",
        ) as client:
            return await client.get("/api/failure")

    response = asyncio.run(request())
    assert response.status_code == 500
    assert response.json() == {
        "code": "service_unavailable",
        "message": "Service indisponible.",
    }
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "permissions-policy" in response.headers
    assert "private diagnostic" not in response.text
