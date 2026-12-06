"""Routage principal du site."""

from django.contrib import admin
from django.urls import include, path

from cv.medias import servir_media

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cv.urls")),
    path("media/<path:path>", servir_media, name="media"),
]

handler404 = "cv.views.page_not_found"
handler500 = "cv.views.server_error"
