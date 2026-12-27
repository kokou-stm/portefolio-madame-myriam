from django.apps import apps
from django.core.management.base import BaseCommand

from cv.visuels import CHAMPS, preparer


class Command(BaseCommand):
    help = "Prépare les variantes WebP des images déjà chargées, sans modifier les originaux."

    def handle(self, *args, **options):
        for nom, champ in CHAMPS.items():
            modele = apps.get_model("cv", nom)
            objets = modele.objects.exclude(**{champ: ""}).only(champ)
            total = 0
            for objet in objets.iterator():
                preparer(getattr(objet, champ))
                total += 1
            self.stdout.write(f"{nom} — {total} image(s) examinée(s)")
