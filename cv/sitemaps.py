"""Plan du site (sitemap.xml) pour l'indexation par les moteurs de recherche."""

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article


class PagesStatiques(Sitemap):
    """Les pages principales du site."""

    priority = 0.8
    changefreq = "monthly"
    protocol = "https"

    def items(self):
        return [
            "accueil",
            "biographie",
            "parcours",
            "realisations",
            "engagements",
            "publications",
            *(["oara"] if settings.OARA_ACTIVE else []),
            "galerie",
            "contact",
        ]

    def location(self, item):
        return reverse(item)


class ArticlesSitemap(Sitemap):
    """Les publications (articles / tribunes) en ligne."""

    priority = 0.6
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        return Article.publies.all()

    def lastmod(self, obj):
        return obj.modifie_le

    def location(self, obj):
        return obj.get_absolute_url()
