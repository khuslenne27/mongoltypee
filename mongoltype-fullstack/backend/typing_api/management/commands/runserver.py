import os

from django.contrib.staticfiles.management.commands.runserver import Command as StaticRunserver
from django.core.management import call_command
from django.utils.autoreload import DJANGO_AUTORELOAD_ENV


class Command(StaticRunserver):
    def run(self, **options):
        # Prepare the database once in the parent, before Django starts reloading.
        if not options["use_reloader"] or os.environ.get(DJANGO_AUTORELOAD_ENV) != "true":
            call_command("setup_typing", stdout=self.stdout, stderr=self.stderr)
        super().run(**options)
