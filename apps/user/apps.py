from django.apps import AppConfig


class UserConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.user"

    def ready(self):
        from services.utils.uploads import connect_upload_cleanup

        connect_upload_cleanup()
