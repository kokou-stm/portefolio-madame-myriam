"""Contrôle de préparation à la mise en ligne, sans lecture des soumissions."""
from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def verifier_notice(app_configs, **kwargs):
    if settings.PREVISUALISATION or settings.CONTACT_NOTICE.strip():
        return []
    return [Warning(
        "La notice complémentaire de confidentialité du formulaire est vide.",
        hint="Faire valider le texte puis renseigner CONTACT_NOTICE avant publication.",
        id="cv.W001",
    )]
