"""Copie éditoriale unique avant activation de l’OARA, sur le disque privé du site."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from cv.models import Profil


# Liste explicite pour exclure comptes, messages, appareils et codes de connexion.
CONTENUS = (
    "cv.Profil", "cv.Chiffre", "cv.Experience", "cv.Formation", "cv.Competence",
    "cv.Distinction", "cv.Realisation", "cv.Rubrique", "cv.Article", "cv.Photo",
    "cv.Video", "cv.ReglagesAccueil",
)


class Command(BaseCommand):
    help = "Conserve une copie privée des contenus et des médias avant la mise en ligne."

    def handle(self, *args, **options):
        if Profil._meta.db_table not in connection.introspection.table_names():
            return  # Première installation, avant les migrations.
        if not Profil.objects.exists():
            return
        medias = Path(settings.MEDIA_ROOT).resolve()
        dossier = Path(settings.DONNEES_PERSISTANTES).resolve() / ".sauvegardes"
        if dossier.is_symlink() or dossier.is_relative_to(medias) or dossier.is_relative_to(
            Path(settings.STATIC_ROOT).resolve()
        ):
            raise CommandError("Un dossier de sauvegarde privé est requis.")
        dossier.mkdir(mode=0o700, exist_ok=True)
        destination = dossier / "avant-oara.zip"
        if destination.exists():
            self.stdout.write("Copie éditoriale déjà présente, conservée.")
            return

        with TemporaryDirectory(dir=dossier) as tmp:
            archive = Path(tmp) / "copie.zip"
            fixture = Path(tmp) / "contenus.json"
            with transaction.atomic():
                if connection.vendor == "postgresql" and not connection.savepoint_ids:
                    with connection.cursor() as curseur:
                        curseur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                call_command("dumpdata", *CONTENUS, output=str(fixture), verbosity=0)
            with ZipFile(archive, "x", compression=ZIP_STORED) as z:
                z.write(fixture, "contenus.json", compress_type=ZIP_DEFLATED)
                for fichier in medias.rglob("*"):
                    relatif = fichier.relative_to(medias)
                    if relatif.parts[0] == "variantes" or fichier.is_symlink():
                        continue
                    if fichier.is_file() and fichier.resolve().is_relative_to(medias):
                        z.write(fichier, "media/" + relatif.as_posix())
            with ZipFile(archive) as z:
                if z.testzip() or z.read("contenus.json") != fixture.read_bytes():
                    raise CommandError("Échec du contrôle de la sauvegarde éditoriale.")
            archive.chmod(0o600)
            if not destination.exists():
                archive.rename(destination)
        self.stdout.write("Sauvegarde éditoriale privée vérifiée.")
