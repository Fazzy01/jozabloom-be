"""
Delete admin uploads that no record uses: e.g. an image uploaded in the form and then the
form was cancelled. Files younger than --min-age-hours are kept so an admin mid-edit isn't
affected. Run daily (see deploy/setup_server.sh); use --dry-run to only list them.
"""
import os
import time

from django.conf import settings
from django.core.management.base import BaseCommand

from services.utils.uploads import UPLOAD_PREFIX, is_referenced


class Command(BaseCommand):
    help = "Delete uploaded images that no record references."

    def add_arguments(self, parser):
        parser.add_argument("--min-age-hours", type=float, default=24)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, min_age_hours, dry_run, **kwargs):
        root = os.path.join(settings.MEDIA_ROOT, UPLOAD_PREFIX)
        cutoff = time.time() - min_age_hours * 3600
        removed = 0
        for dirpath, _, files in os.walk(root):
            for name in files:
                full = os.path.join(dirpath, name)
                if os.path.getmtime(full) > cutoff:
                    continue
                rel = os.path.relpath(full, settings.MEDIA_ROOT).replace(os.sep, "/")
                if is_referenced(rel):
                    continue
                removed += 1
                self.stdout.write(f"{'would delete' if dry_run else 'deleted'} {rel}")
                if not dry_run:
                    os.remove(full)
        self.stdout.write(f"{removed} unused upload(s) {'found' if dry_run else 'removed'}.")
