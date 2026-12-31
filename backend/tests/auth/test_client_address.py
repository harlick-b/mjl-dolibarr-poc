from starlette.requests import Request

from app.auth.client_address import client_address


def request(
    headers: list[tuple[bytes, bytes]], client: str = "10.0.0.12", app=None
) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/auth/session",
            "headers": headers,
            "client": (client, 1234),
            "app": app,
        }
    )


def test_render_staging_uses_cloudflare_client_address_only_with_edge_evidence():
    through_render = request(
        [
            (b"cf-connecting-ip", b"203.0.113.42"),
            (b"cf-ray", b"8abc123def456789-CDG"),
            (b"x-forwarded-for", b"192.0.2.99"),
        ]
    )
    spoofed_direct = request(
        [
            (b"cf-connecting-ip", b"203.0.113.42"),
            (b"x-forwarded-for", b"192.0.2.99"),
        ]
    )

    assert client_address(through_render, "supabase-staging-v1") == "203.0.113.42"
    assert client_address(spoofed_direct, "supabase-staging-v1") == "10.0.0.12"
    assert client_address(through_render, "local-v1") == "10.0.0.12"


def test_vm_uses_nginx_client_address_only_from_private_gateway():
    through_nginx = request(
        [(b"x-mjl-client-ip", b"203.0.113.42")], client="192.168.240.254"
    )
    other_private_container = request(
        [(b"x-mjl-client-ip", b"203.0.113.42")], client="192.168.240.9"
    )
    spoofed_direct = request([(b"x-mjl-client-ip", b"203.0.113.42")], client="8.8.8.8")
    malformed = request(
        [(b"x-mjl-client-ip", b"not-an-address")], client="192.168.240.254"
    )

    assert (
        client_address(through_nginx, "vm-rehearsal-v1", "192.168.240.254")
        == "203.0.113.42"
    )
    assert client_address(through_nginx, "vm-v1", "192.168.240.254") == "203.0.113.42"
    assert (
        client_address(other_private_container, "vm-v1", "192.168.240.254")
        == "192.168.240.9"
    )
    assert client_address(spoofed_direct, "vm-v1") == "8.8.8.8"
    assert client_address(malformed, "vm-v1", "192.168.240.254") == "192.168.240.254"
    assert client_address(through_nginx, "local-v1") == "192.168.240.254"


def test_vm_endpoint_limit_separates_gateway_visitors_and_rejects_private_forgery(
    monkeypatch,
):
    from types import SimpleNamespace

    import AppMain.asgi as asgi

    limited_keys: list[str] = []
    policy = SimpleNamespace(
        fixture="vm-rehearsal-v1",
        trusted_proxy_address="192.168.240.254",
        ip_window_seconds=60,
        ip_limit=120,
        secure=True,
    )

    class FakeSession:
        def __init__(self, engine):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def begin(self):
            return self

    def limit(db, key, window, maximum):
        limited_keys.append(key)
        return False

    monkeypatch.setattr(asgi, "Session", FakeSession)
    app = SimpleNamespace(
        state=SimpleNamespace(
            auth=SimpleNamespace(
                engine=object(),
                policy=policy,
                limit=limit,
                limit_retry_after=lambda db, key, window: window,
            )
        )
    )

    for address, socket_address in (
        ("203.0.113.42", "192.168.240.254"),
        ("198.51.100.20", "192.168.240.254"),
        ("203.0.113.99", "192.168.240.9"),
    ):
        assert asgi.endpoint_limit(
            request(
                [(b"x-mjl-client-ip", address.encode())],
                client=socket_address,
                app=app,
            )
        ) == (False, 60)

    assert limited_keys == [
        "endpoint:203.0.113.42",
        "endpoint:198.51.100.20",
        "endpoint:192.168.240.9",
    ]
