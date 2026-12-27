from django.conf import settings

from .models import Profil, ReglagesAccueil


def profil(request):
    """Contexte commun à l'en-tête public et à l'espace de publication."""
    reglages = ReglagesAccueil.objects.filter(pk=1).only("afficher_expertise").first()
    return {
        "profil": Profil.objects.first(),
        "expertises_actives": not reglages or reglages.afficher_expertise,
        "oara_active": settings.OARA_ACTIVE,
        "previsualisation": settings.PREVISUALISATION,
    }
