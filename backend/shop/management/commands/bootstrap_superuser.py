import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


ENVIRONMENT_KEYS = (
    "DJANGO_SUPERUSER_USERNAME",
    "DJANGO_SUPERUSER_EMAIL",
    "DJANGO_SUPERUSER_PASSWORD",
)


class Command(BaseCommand):
    help = "Create the configured Django superuser if it does not exist."

    def handle(self, *args, **options):
        config = {key: os.environ.get(key, "") for key in ENVIRONMENT_KEYS}
        if not any(config.values()):
            self.stdout.write("No superuser environment variables set; skipping.")
            return

        missing = [key for key, value in config.items() if not value]
        if missing:
            raise CommandError(
                "Set all superuser environment variables; missing: "
                + ", ".join(missing)
            )

        username = config["DJANGO_SUPERUSER_USERNAME"].strip()
        email = config["DJANGO_SUPERUSER_EMAIL"].strip()
        password = config["DJANGO_SUPERUSER_PASSWORD"]
        if not username or not email or not password:
            raise CommandError("Superuser username, email, and password must not be blank.")

        user_model = get_user_model()
        user = user_model._default_manager.filter(username=username).first()
        if user:
            if user.is_staff and user.is_superuser:
                self.stdout.write(f"Superuser {username!r} already exists; skipping.")
                return
            raise CommandError(
                f"Username {username!r} already exists and is not a superuser."
            )

        user_model._default_manager.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(self.style.SUCCESS(f"Created superuser {username!r}."))
