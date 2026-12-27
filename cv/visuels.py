"""Variantes WebP facultatives. Aucune transformation d'image au chargement d'une page."""

import hashlib
import io
import json
import logging
from functools import partial

from django.core.cache import cache
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageOps

logger = logging.getLogger("cv")

CHAMPS = {
    "Article": "image",
    "Photo": "image",
    "Profil": "photo",
    "Experience": "photo",
    "Distinction": "photo",
    "Realisation": "photo",
}


def index_visuel(fichier):
    # Les stockages configurés dans ce projet attribuent un nouveau nom à chaque envoi.
    cle = hashlib.sha256(fichier.name.encode()).hexdigest()
    return f"variantes/v1/{cle}.json"


def preparer(fichier):
    """N'écrit que des dérivés. L'index est créé en dernier et fait foi."""
    if not fichier:
        return
    stockage = fichier.storage
    index = index_visuel(fichier)
    try:
        if stockage.exists(index):
            return
        with stockage.open(fichier.name, "rb") as flux, Image.open(flux) as original:
            if getattr(original, "is_animated", False) or original.width * original.height > 32000000:
                return
            image = ImageOps.exif_transpose(original)
            variantes = []
            for largeur in (400, 720, 1080):
                if largeur > image.width:
                    break
                sortie = io.BytesIO()
                hauteur = max(1, round(largeur * image.height / image.width))
                image.resize((largeur, hauteur), Image.Resampling.LANCZOS).save(
                    sortie, "WEBP", quality=85
                )
                nom = index[:-5] + f"-{largeur}.webp"
                if not stockage.exists(nom):
                    nom = stockage.save(nom, ContentFile(sortie.getvalue()))
                variantes.append([nom, largeur])
            donnees = {"largeur": image.width, "hauteur": image.height, "variantes": variantes}
        stockage.save(index, ContentFile(json.dumps(donnees).encode()))
        cache.delete(index)
    except Exception:
        # Une erreur du stockage de vignettes ne doit jamais annuler une publication.
        logger.warning("Création des variantes impossible pour %s.", index, exc_info=True)


def apres_envoi(sender, instance, raw, **kwargs):
    fichier = getattr(instance, CHAMPS[sender.__name__])
    if fichier and not raw and not fichier._committed:
        instance._nouveau_visuel = True


def apres_ecriture(sender, instance, using, **kwargs):
    if instance.__dict__.pop("_nouveau_visuel", False):
        fichier = getattr(instance, CHAMPS[sender.__name__])
        transaction.on_commit(partial(preparer, fichier), using=using)


def variantes_de(fichier):
    if not fichier:
        return {}
    index = index_visuel(fichier)
    donnees = cache.get(index)
    if donnees is None:
        try:
            with fichier.storage.open(index, "rb") as flux:
                donnees = json.load(flux)
        except FileNotFoundError:
            donnees = {}
        except Exception:
            logger.warning("Index de visuel indisponible pour %s.", index)
            donnees = {}
        cache.set(index, donnees, timeout=3600 if donnees else 60)
    return {
        **donnees,
        "srcset": ", ".join(
            f"{fichier.storage.url(nom)} {largeur}w"
            for nom, largeur in donnees.get("variantes", [])
        ),
    }
