# Deploying to Render

1. In Render, choose **New → Blueprint** and connect this repository. Render reads
   `render.yaml` to create the Django API, Next.js website, and PostgreSQL database.
2. Deploy the blueprint. The frontend and API are configured to use each other's
   Render hostnames, and the API runs migrations and collects static files during build.
3. If the application needs email, add `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD`
   to the `project-ecom-api` service environment in Render.

The blueprint uses Render's free plans for an initial demo. Free services can spin
down when idle, and free PostgreSQL databases are temporary; use an appropriate paid
plan before relying on this deployment for persistent customer or order data.
