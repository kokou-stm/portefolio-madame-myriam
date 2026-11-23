from django.contrib.sitemaps.views import sitemap
from django.urls import path

from . import views
from .sitemaps import ArticlesSitemap, PagesStatiques

sitemaps = {"pages": PagesStatiques, "articles": ArticlesSitemap}

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("biographie/", views.biographie, name="biographie"),
    path("parcours/", views.parcours, name="parcours"),
    path("realisations/", views.realisations, name="realisations"),
    path("engagements/", views.engagements, name="engagements"),
    path("actualites/", views.publications, name="publications"),
    path("actualites/<slug:slug>/", views.article, name="article"),
    path("galerie/", views.galerie, name="galerie"),
    path("contact/", views.contact, name="contact"),
    # Espace administration sur-mesure
    path("connexion/", views.connexion_admin, name="connexion_admin"),
    path("connexion/2fa/", views.connexion_2fa, name="connexion_2fa"),
    path("deconnexion/", views.deconnexion_admin, name="deconnexion_admin"),
    path("espace-admin/", views.admin_dashboard, name="admin_dashboard"),
    path("espace-admin/publier/", views.admin_article_creer, name="admin_article_creer"),
    path("espace-admin/modifier/<int:pk>/", views.admin_article_modifier, name="admin_article_modifier"),
    path("espace-admin/supprimer/<int:pk>/", views.admin_article_supprimer, name="admin_article_supprimer"),
    path("espace-admin/reactiver/<int:pk>/", views.admin_article_reactiver, name="admin_article_reactiver"),
    # Gestion des vidéos YouTube
    path("espace-admin/video/ajouter/", views.admin_video_creer, name="admin_video_creer"),
    path("espace-admin/video/modifier/<int:pk>/", views.admin_video_modifier, name="admin_video_modifier"),
    path("espace-admin/video/supprimer/<int:pk>/", views.admin_video_supprimer, name="admin_video_supprimer"),
    # Gestion des photos de la galerie
    path("espace-admin/photo/ajouter/", views.admin_photo_creer, name="admin_photo_creer"),
    path("espace-admin/photo/modifier/<int:pk>/", views.admin_photo_modifier, name="admin_photo_modifier"),
    path("espace-admin/photo/supprimer/<int:pk>/", views.admin_photo_supprimer, name="admin_photo_supprimer"),
    # Gestion des e-mails autorisés (Whitelist 2FA)
    path("espace-admin/email-autorise/ajouter/", views.admin_email_autorise_creer, name="admin_email_autorise_creer"),
    path("espace-admin/email-autorise/supprimer/<int:pk>/", views.admin_email_autorise_supprimer, name="admin_email_autorise_supprimer"),
    # Appareils de confiance (validés par code e-mail)
    path("espace-admin/appareil/supprimer/<int:pk>/", views.admin_appareil_supprimer, name="admin_appareil_supprimer"),
]

