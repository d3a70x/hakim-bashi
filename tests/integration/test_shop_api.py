"""Store catalog, access control, and fulfillment through HTTP."""

import base64
from pathlib import Path

import pytest

from app.core.config import Settings
from tests.helpers import running_client
from tests.integration.test_clinic_api import clinic_app
from tests.integration.test_clinic_api import clinic_database as clinic_database

pytestmark = [pytest.mark.db, pytest.mark.asyncio]

PNG = (
    "data:image/png;base64,"
    + base64.b64encode(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="
        )
    ).decode()
)


async def test_catalog_and_fulfillment(clinic_database: tuple[Settings, Path]) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        login = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        admin = "/api/v1/admin/shop"
        public = "/api/v1/shop"
        assert (await client.get(f"{admin}/products")).status_code == 401
        category = await client.post(f"{admin}/categories", headers=headers, json={"name": "عسل"})
        assert category.status_code == 201, category.text
        category_id = category.json()["id"]
        assert (
            await client.post(f"{admin}/categories", headers=headers, json={"name": "عسل"})
        ).status_code == 409
        body = {
            "category_id": category_id,
            "name": "عسل",
            "price": 100000,
            "stock": 5,
            "size": "500 گرم",
            "description": "نمونه",
            "image_data": PNG,
        }
        invalid = await client.post(
            f"{admin}/products", headers=headers, json={**body, "image_data": "bad"}
        )
        assert invalid.status_code == 422
        products = []
        for name, active in [("عسل یک", True), ("عسل دو", True), ("عسل سه", False)]:
            response = await client.post(
                f"{admin}/products", headers=headers, json={**body, "name": name, "active": active}
            )
            assert response.status_code == 201, response.text
            products.append(response.json())
        first, second, hidden = products
        listed = await client.get(f"{public}/products")
        assert {p["id"] for p in listed.json()["items"]} == {first["id"], second["id"]}
        image = await client.get(listed.json()["items"][0]["image_url"])
        assert image.status_code == 200 and image.headers["content-type"] == "image/png"
        assert (await client.get(hidden["image_url"])).status_code == 401
        assert (await client.get(hidden["image_url"], headers=headers)).status_code == 200
        assert (await client.get(f"{public}/products/{hidden['id']}/image")).status_code == 404
        assert (
            await client.delete(f"{admin}/categories/{category_id}", headers=headers)
        ).status_code == 409
        category_path = f"{admin}/categories/{category_id}"
        assert (
            await client.put(category_path, headers=headers, json={"name": "عسل", "active": False})
        ).status_code == 200
        assert (await client.get(f"{public}/products")).json()["total"] == 0
        assert (
            await client.put(category_path, headers=headers, json={"name": "عسل", "active": True})
        ).status_code == 200
        product_path = f"{admin}/products/{first['id']}"
        updated = await client.put(
            product_path,
            headers=headers,
            json={
                "category_id": category_id,
                "name": "عسل ویرایش",
                "price": 120000,
                "active": True,
                "image_data": PNG,
            },
        )
        assert updated.status_code == 200, updated.text
        stock = await client.patch(
            f"{product_path}/stock", headers=headers, json={"quantity_delta": -2}
        )
        assert stock.json()["stock"] == 3
        assert (
            await client.patch(
                f"{product_path}/stock", headers=headers, json={"quantity_delta": -4}
            )
        ).status_code == 409
        order_body = {
            "first_name": "علی",
            "last_name": "نمونه",
            "phone": "۰۹۱۲۳۴۵۶۷۸۹",
            "address": "تهران",
            "items": [{"product_id": first["id"], "quantity": 2}],
            "code": "123456",
        }
        assert (
            await client.post(f"{public}/orders/verify/request", json={"mobile": "09123456789"})
        ).status_code == 202
        assert (
            await client.post(f"{public}/orders", json={**order_body, "code": "999999"})
        ).status_code == 401
        assert (
            await client.post(
                f"{public}/orders",
                json={**order_body, "items": [{"product_id": hidden["id"], "quantity": 1}]},
            )
        ).status_code == 409
        key = {"Idempotency-Key": "c78648cf-3c72-4d24-8b48-4e299dacfb26"}
        order = await client.post(f"{public}/orders", headers=key, json=order_body)
        assert order.status_code == 201, order.text
        assert (await client.post(f"{public}/orders", json=order_body)).status_code == 401
        receipt = order.json()
        assert receipt["total"] == 240000 and receipt["status"] == "AWAITING_PAYMENT"
        retry = await client.post(f"{public}/orders", headers=key, json=order_body)
        assert receipt["id"] == retry.json()["id"]
        assert (
            await client.post(
                f"{public}/orders", headers=key, json={**order_body, "address": "شیراز"}
            )
        ).status_code == 409
        order_path = f"{admin}/orders/{receipt['id']}"
        assert (
            await client.post(f"{order_path}/confirm-shipment", headers=headers)
        ).status_code == 409
        paid = await client.post(
            f"{order_path}/confirm-payment", headers=headers, json={"reference": "cash-1"}
        )
        assert paid.status_code == 200, paid.text
        assert paid.json()["status"] == "PAID" and paid.json()["phone"] == "09123456789"
        assert (await client.get(product_path, headers=headers)).json()["stock"] == 1
        assert (
            await client.post(
                f"{order_path}/confirm-payment", headers=headers, json={"reference": "cash-1"}
            )
        ).status_code == 409
        pending = await client.get(f"{admin}/orders", headers=headers, params={"status": "PAID"})
        assert pending.json()["total"] == 1
        shipped = await client.post(f"{order_path}/confirm-shipment", headers=headers)
        assert shipped.status_code == 200 and shipped.json()["status"] == "SHIPPED"
        assert (
            await client.post(f"{order_path}/confirm-shipment", headers=headers)
        ).status_code == 409
        assert (await client.delete(product_path, headers=headers)).status_code == 204
        assert (await client.get(first["image_url"], headers=headers)).status_code == 404
        assert (await client.get(order_path, headers=headers)).json()["items"][0][
            "product_name"
        ] == "عسل ویرایش"
        for product in (second, hidden):
            assert (
                await client.delete(f"{admin}/products/{product['id']}", headers=headers)
            ).status_code == 204
        renamed = await client.put(
            f"{admin}/categories/{category_id}", headers=headers, json={"name": "عسل تازه"}
        )
        assert renamed.status_code == 200
        assert (
            await client.delete(f"{admin}/categories/{category_id}", headers=headers)
        ).status_code == 204
        assert (await client.get(f"{public}/categories")).json() == []
