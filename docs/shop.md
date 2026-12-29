# Store API

The store is available with the clinic database enabled. Prices and order totals are whole Toman. Administrative endpoints require a bearer token from `POST /api/v1/auth/admin/login` with a SUPER_ADMIN or DOCTOR role. The API prefix is configurable.

## Categories

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/v1/admin/shop/categories | List categories, including inactive ones |
| POST | /api/v1/admin/shop/categories | Create a category |
| PUT | /api/v1/admin/shop/categories/{id} | Update name and active state |
| DELETE | /api/v1/admin/shop/categories/{id} | Remove a category with no current products |

Category writes accept `{"name":"عسل","active":true}`. Products in an inactive category are hidden from the public catalog.

## Products

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/v1/admin/shop/products | List products with optional active, category_id, search, limit and offset |
| GET | /api/v1/admin/shop/products/{id} | Read a product |
| POST | /api/v1/admin/shop/products | Create a product with an image |
| PUT | /api/v1/admin/shop/products/{id} | Replace product details, optionally replacing its image |
| PATCH | /api/v1/admin/shop/products/{id}/stock | Adjust stock by a signed quantity_delta |
| DELETE | /api/v1/admin/shop/products/{id} | Remove a product from the catalog |
| GET | /api/v1/admin/shop/products/{id}/image | Read the image, including for inactive products |

Example create body

```json
{
  "category_id": 1,
  "name": "عسل چندگیاه",
  "description": "عسل در بسته‌بندی شیشه‌ای",
  "size": "۵۰۰ گرم",
  "price": 420000,
  "stock": 10,
  "active": true,
  "image_data": "data:image/webp;base64,..."
}
```

Images must be JPEG, PNG or WebP data URLs, up to 2 MB decoded. Update accepts the same product fields except stock, and an optional image_data. Use `{"quantity_delta":-2}` or `{"quantity_delta":5}` for stock changes. Stock cannot become negative. Deletion preserves historical order items.

## Orders

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/v1/admin/shop/orders | List newest first, optionally filtering status, limit and offset |
| GET | /api/v1/admin/shop/orders/{id} | Read delivery details and order items |
| POST | /api/v1/admin/shop/orders/{id}/confirm-payment | Manually record a received payment with `{"reference":"receipt-123"}` |
| POST | /api/v1/admin/shop/orders/{id}/confirm-shipment | Confirm shipment of a paid order |

Statuses are AWAITING_PAYMENT, PAID and SHIPPED. Payment confirmation deducts stock atomically once. An unpaid order does not reserve stock; confirmation returns 409 if stock is insufficient. Confirm shipment only after the goods have been sent. No payment gateway is connected.

## Public endpoints

`GET /api/v1/shop/categories` and `GET /api/v1/shop/products` expose active categories and products. Product images are available at `GET /api/v1/shop/products/{id}/image` for visible products. Product listing supports category_id, search, limit and offset.

Guests can submit `POST /api/v1/shop/orders` with first_name, last_name, phone, address and items containing product_id and quantity. The server calculates the total from current prices. The response contains only id, total and status. An optional UUID `Idempotency-Key` header safely repeats the same request after a connection failure. Reusing the key with different details returns 409.
