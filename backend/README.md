# Backend setup

## Razorpay payments

Set `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in the backend environment to the credentials for your Razorpay account. Use test-mode credentials during development. Keep the secret on the backend; the frontend receives only the public key ID.

Checkout charges are created in INR from server-side product prices. Apply the Django migrations before starting the backend:

```bash
python manage.py migrate
```
