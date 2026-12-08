from django.core.management.base import BaseCommand
from django.core.management import call_command
class Command(BaseCommand):
    help='Create tables and add development word lists'
    def handle(self,*args,**kwargs):
        call_command('migrate',interactive=False)
        call_command('seed_words')
        call_command('import_dictionary')
        call_command('import_mongolian')
        self.stdout.write(self.style.SUCCESS('Database and word lists are ready.'))
