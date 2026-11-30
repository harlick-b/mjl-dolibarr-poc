from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse

MUTATION_HEADERS = {
    "parameters": [
        {"in": "header", "name": name, "required": True, "schema": {"type": "string"}}
        for name in ("X-CSRF-Token", "Origin")
    ]
}


def created(
    request: Request, path: str, payload: dict[str, Any], status: int = 201
) -> Response:
    response = JSONResponse(payload, status_code=status)
    if status == 201:
        response.headers["Location"] = f"{request.app.state.auth.policy.origin}{path}"
    return response
