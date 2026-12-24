# Backend setup

## Razorpay payments

Set `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in the backend environment to the credentials for your Razorpay account. Use test-mode credentials during development. Keep the secret on the backend; the frontend receives only the public key ID.

Checkout charges are created in INR from server-side product prices. Apply the Django migrations before starting the backend:

```bash
python manage.py migrate
```

## Product images and sizes

Create products in Django admin at `/admin/`. A product can use an external image URL, an uploaded image file, or both (the uploaded file is displayed when present). Uploaded files are stored under `MEDIA_ROOT`. Add available sizes as a comma-separated list, such as `XS, S, M, L, XL`; customers choose a size before adding the product to checkout. The Render free service uses ephemeral storage, so use an external image URL or configure persistent storage if uploaded images must survive a redeploy.

The public `GET /products/` API also returns 30 ready-to-use demo products, including T-shirts, pants, and shoes with image URLs and size options.

To set different prices and stock quantities for each size, edit the product's **Size prices** and **Size stocks** JSON fields in Django admin. For example, use `{"M": "499.00", "XL": "599.00"}` for prices and `{"M": 5, "XL": 2}` for stock. Prices and availability follow the selected size; sizes without a size-specific value use the product's base price or stock.

Checkout collects a delivery name, phone number, street address, city, state, postal code, and country. The API requires these details for both cash-on-delivery and Razorpay orders and stores a copy with each order.
