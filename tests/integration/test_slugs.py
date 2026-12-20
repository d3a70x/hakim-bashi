"""Exercise the stateless example through its versioned API."""

import pytest

from app.core.config import Settings
from app.factory import create_app
from examples.stateless_module.router import router
from tests.helpers import running_client


@pytest.mark.asyncio
async def test_slug_api() -> None:
    app = create_app(Settings(), api_routers=(router,))
    async with running_client(app) as client:
        success = await client.post("/api/v1/slugs", json={"text": "Ça va?"})
        assert success.json() == {"slug": "ca-va"}
        business_error = await client.post("/api/v1/slugs", json={"text": "!!!!!"})
        assert business_error.status_code == 422
        assert business_error.json()["code"] == "EMPTY_SLUG"

        validation = await client.post(
            "/api/v1/slugs", json={"text": ["private-value"], "private-key": "private-value"}
        )
        assert validation.status_code == 422
        assert validation.headers["content-type"] == "application/problem+json"
        assert validation.json()["code"] == "VALIDATION_ERROR"
        assert {"location": ["body", "text"], "code": "string_type"} in validation.json()["errors"]
        assert "private-" not in validation.text
        assert validation.json()["request_id"] == validation.headers["X-Request-ID"]

        schema = (await client.get("/openapi.json")).json()
        content = schema["paths"]["/api/v1/slugs"]["post"]["responses"]["422"]["content"]
        assert list(content) == ["application/problem+json"]
