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

To charge different prices for different sizes, open the product in Django admin and use the **Size prices** rows below the product form. Enter each size and its own price, for example `M - 499.00` and `XL - 599.00`. The selected row overrides the product's base price during checkout. Sizes without a row use the base product price.

Checkout collects a delivery name, phone number, street address, city, state, postal code, and country. The API requires these details for both cash-on-delivery and Razorpay orders and stores a copy with each order.
