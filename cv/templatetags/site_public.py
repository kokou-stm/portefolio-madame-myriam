"""Adaptateurs de présentation du site public. Les textes sont lus sans réécriture."""

import json
import re
from pathlib import Path
from urllib.parse import urlencode

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import Truncator

from cv.editorial import CARTES, DESCRIPTIONS_PHOTOS, PAGES
from cv.visuels import variantes_de

register = template.Library()


@register.inclusion_tag("cv/_image.html")
def visuel(url, fichier, alt, format="carte", chargement="lazy"):
    tailles = {
        "carte": "(max-width: 650px) 92vw, (max-width: 1000px) 46vw, 390px",
        "article": "(max-width: 810px) 92vw, 768px",
        "une": "(max-width: 900px) 92vw, 620px",
        "portrait": "(max-width: 680px) 206px, (max-width: 1160px) 37vw, 445px",
        "bio": "200px",
    }
    return {
        "image": variantes_de(fichier) if fichier and fichier.url == url else {},
        "url": url,
        "alt": alt,
        "tailles": tailles[format],
        "chargement": chargement,
        "prioritaire": format == "portrait",
    }


@register.filter
def description_photo(photo):
    nom = Path(photo.image.name or "").name
    return photo.legende or DESCRIPTIONS_PHOTOS.get(nom) or f"Photographie de la galerie {photo.pk}"


@register.filter
def presentation(texte):
    """Extrait des phrases entières en l'absence de résumé saisi dans le CMS."""
    if not texte:
        return ""
    phrases = re.split(r"(?<=[.!?])\s+", texte.strip())
    resultat = phrases[0]
    for phrase in phrases[1:]:
        if len(resultat) + len(phrase) > 540:
            break
        resultat += " " + phrase
    return resultat


@register.filter
def nom_affiche(nom):
    return re.sub(r"^Myriam Dossou[- ]d['’]Almeida$", "Myriam Dossou-d’Almeida", nom or "")


def image_article(article):
    carte = CARTES.get(article.slug)
    fichier = article.image_fichier or article.image.name or ""
    if carte and carte[1] == article.titre and Path(fichier).name == carte[2]:
        return static(f"img/partage/{carte[0]}.jpg"), True
    return article.image_src or static("img/og-image.jpg"), False


@register.simple_tag(takes_context=True)
def metadonnees(context):
    request = context["request"]
    nom_vue = request.resolver_match.url_name if request.resolver_match else ""
    profil = context.get("profil")
    nom = getattr(profil, "nom", "") or "Myriam Dossou-d’Almeida"
    article = context.get("article") if nom_vue == "article" else None
    canon = request.build_absolute_uri(request.path)
    page = context.get("page")
    if nom_vue == "publications" and page and page.number > 1:
        params = {"page": page.number}
        if context.get("rubrique_active"):
            params["rubrique"] = context["rubrique_active"].slug
        canon += "?" + urlencode(params)
    if article:
        titre = article.titre
        description = Truncator(strip_tags(article.chapo or article.titre)).chars(185)
        photo, dimensions = image_article(article)
        type_page = "article"
    elif nom_vue in PAGES:
        titre, description = PAGES[nom_vue]
        if nom_vue == "accueil":
            titre = getattr(profil, "titre", "") or "Assurance et protection sociale"
        photo, dimensions = static(f"img/partage/{nom_vue}.jpg"), True
        type_page = "profile" if nom_vue == "biographie" else "website"
    else:
        return {"prive": True}
    image = request.build_absolute_uri(photo)
    racine = request.build_absolute_uri(reverse("accueil"))
    personne = {
        "@type": "Person", "@id": racine + "#myriam",
        "name": nom, "url": racine,
        "alternateName": ["Myriam Dossou-D'Almeida", "Myriam Dossou", "Myriam Dossou de Souza d'Almeida"],
        "jobTitle": getattr(profil, "sous_titre", "") or getattr(profil, "titre", ""),
        "birthPlace": {"@type": "Place", "name": "Lomé, Togo"},
        "nationality": "Togolaise",
        "image": request.build_absolute_uri(static("img/og-image.jpg")),
        "sameAs": [url for cle in ("facebook", "twitter", "instagram", "tiktok", "linkedin")
                   if (url := getattr(profil, cle, ""))] + [
            "https://fr.wikipedia.org/wiki/Myriam_Dossou_D%27Almeida",
            "https://www.afis.africa/fr/portrait/myriam-dossou-dalmeida/",
        ],
    }
    graph = [personne]
    if article and article.est_visible:
        objet = {
            "@type": "Article", "headline": titre, "mainEntityOfPage": canon,
            "description": description, "image": image, "inLanguage": "fr",
            "datePublished": article.publie_le.isoformat(),
            "dateModified": article.modifie_le.isoformat(),
        }
        if article.rubrique:
            objet["articleSection"] = article.rubrique.nom
            if article.rubrique.slug == "tribunes":
                objet["author"] = {"@id": personne["@id"]}
        graph.append(objet)
    # Échapper les délimiteurs HTML, même dans les champs saisis depuis le CMS.
    schema = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return {
        "titre": f"{titre} — {nom}", "description": description,
        "image": image, "dimensions": dimensions, "type": type_page, "url": canon,
        "prive": settings.PREVISUALISATION or bool(article and not article.est_visible),
        "schema": schema.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"),
    }
