"""Chargement à la demande des anciennes vidéos YouTube intégrées aux publications."""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

from django.template.loader import render_to_string
from django.utils.safestring import mark_safe


class Lecteurs(HTMLParser):
    def __init__(self, texte):
        super().__init__()
        self.debuts = [0] + [m.end() for m in re.finditer("\n", texte)]
        self.lecteur = None
        self.remplacements = []

    def position(self):
        ligne, colonne = self.getpos()
        return self.debuts[ligne - 1] + colonne

    def handle_starttag(self, tag, attrs):
        if tag != "iframe":
            return
        attributs = dict(attrs)
        lien = urlsplit(attributs.get("src") or "")
        if lien.hostname not in {"www.youtube.com", "youtube.com", "www.youtube-nocookie.com"}:
            return
        video = re.fullmatch(r"/embed/([a-zA-Z0-9_-]{11})", lien.path)
        if not video:
            return
        debut = parse_qs(lien.query).get("start", [""])[0]
        self.lecteur = (self.position(), {
            "identifiant": video[1],
            "debut": debut if debut.isdecimal() else "",
            "titre": attributs.get("title") or "Vidéo YouTube",
        })

    def handle_endtag(self, tag):
        if tag == "iframe" and self.lecteur:
            debut, contexte = self.lecteur
            self.remplacements.append((debut, self.position(), contexte))
            self.lecteur = None


def contenu_lecture(article):
    # La source Markdown en base reste intégralement inchangée.
    texte = article.contenu_html
    if "<iframe" not in texte.lower():
        return texte
    analyse = Lecteurs(texte)
    analyse.feed(texte)
    for debut, fin, contexte in reversed(analyse.remplacements):
        rendu = render_to_string("cv/_video_article.html", contexte)
        texte = texte[:debut] + rendu + texte[texte.index(">", fin) + 1:]
    return mark_safe(texte)
