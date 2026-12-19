from django.core.management.base import BaseCommand

from mon_application.scripts.load_commune import importer_communes


class Command(BaseCommand):
    help = "Importe ou met à jour les communes du shapefile de Thiès."

    def handle(self, *args, **options):
        created, updated = importer_communes()
        self.stdout.write(
            self.style.SUCCESS(
                f"Import terminé : {created} commune(s) créée(s), "
                f"{updated} commune(s) mise(s) à jour."
            )
        )
