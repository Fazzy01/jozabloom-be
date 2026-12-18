#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def create_superuser_if_needed():
    """Create superuser automatically if it doesn't exist (deploy convenience)."""
    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.db import DatabaseError

    User = get_user_model()

    username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

    if username and email and password:
        try:
            if not User.objects.filter(is_superuser=True).exists():
                print("Creating superuser...")
                User.objects.create_superuser(
                    username=username, email=email, password=password
                )
                print("Superuser created successfully!")
            else:
                print("Superuser already exists, skipping creation")
        except DatabaseError as e:
            print(f"Database not ready yet: {e}")
        except Exception as e:
            print(f"Error creating superuser: {e}")
    else:
        print("Superuser environment variables not set, skipping superuser creation")


def main():
    """Run administrative tasks."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    if len(sys.argv) > 1 and sys.argv[1] in ["migrate", "runserver"]:
        create_superuser_if_needed()

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
