"""Configuration réservée à une copie publique isolée sans trafic sortant de messagerie."""
import secrets

from .settings import *  # noqa: F403

PREVISUALISATION = True
SECRET_KEY = secrets.token_urlsafe(64)
DEBUG = False
CONTACT_NOTICE = ""
DONNEES_PERSISTANTES = BASE_DIR / ".previsualisation"
MEDIA_ROOT = DONNEES_PERSISTANTES / "media"
STATIC_ROOT = DONNEES_PERSISTANTES / "static"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DONNEES_PERSISTANTES / "db.sqlite3",
}}
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
SECURE_SSL_REDIRECT = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 0
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
if os.environ.get("CODEX_PREVIEW_HOST"):
    ALLOWED_HOSTS.append(os.environ["CODEX_PREVIEW_HOST"])
MIDDLEWARE = ["cv.apercu.LectureSeule", *MIDDLEWARE]
