from fastapi.routing import APIRoute

from AppMain.asgi import create_app


def test_authentication_and_account_routes_have_adopted_owners() -> None:
    app = create_app("postgresql+psycopg://unused:unused@localhost/unused")

    def included(routes):
        for route in routes:
            router = getattr(route, "original_router", None)
            if router is not None:
                yield from included(router.routes)
            else:
                yield route

    routes = {
        route.path: route.endpoint.__module__
        for route in included(app.routes)
        if isinstance(route, APIRoute)
        and route.path.startswith(("/api/v1/auth", "/api/v1/access"))
    }

    assert routes
    assert all(module.startswith("app.webapi.") for module in routes.values())
    assert routes["/api/v1/auth/session"] == "app.webapi.authentication"
    assert routes["/api/v1/auth/password-reset/complete"] == (
        "app.webapi.authentication"
    )
    assert routes["/api/v1/access/users"] == "app.webapi.account_administration"
    assert routes["/api/v1/access/invitations"] == ("app.webapi.account_administration")
