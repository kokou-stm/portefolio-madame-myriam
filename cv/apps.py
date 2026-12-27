from django.apps import AppConfig
from django.db.models.signals import post_save, pre_save


class CvConfig(AppConfig):
    name = "cv"

    def ready(self):
        from . import checks  # noqa: F401
        from .visuels import CHAMPS, apres_ecriture, apres_envoi

        for nom in CHAMPS:
            modele = self.get_model(nom)
            pre_save.connect(apres_envoi, sender=modele)
            post_save.connect(apres_ecriture, sender=modele)
