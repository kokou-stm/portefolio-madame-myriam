#!/usr/bin/env bash
set -euo pipefail

mkdir -p "${DJANGO_DATA_DIR:-.}/media"

if [ -z "${EMAIL_HOST_USER:-}" ] || [ -z "${EMAIL_HOST_PASSWORD:-}" ]; then
  echo "⚠ ALERTE : EMAIL_HOST_USER / EMAIL_HOST_PASSWORD absents."
  echo "  Les codes de validation 2FA ne partiront pas. Vérifier les secrets GitHub."
else
  echo "Configuration SMTP présente."
fi

# Le disque persistant est distinct du répertoire des médias publics.
if [[ -n "${DJANGO_DATA_DIR:-}" ]]; then
  python manage.py sauvegarder_contenus
fi

echo "→ Migrations"
python manage.py migrate --noinput

if [[ -n "${DJANGO_DATA_DIR:-}" && -f "${DJANGO_DATA_DIR:-}/.sauvegardes/avant-oara.zip" ]]; then
  # Le site existe. Conserver les contenus et les comptes tels quels.
  python manage.py preparer_images
else
  python manage.py initialiser
fi

echo "→ Démarrage de Gunicorn"
exec gunicorn config.wsgi:application \
  --bind=0.0.0.0:"${PORT:-8000}" \
  --workers 2 \
  --threads 4 \
  --timeout 120 \
  --access-logfile '-' \
  --error-logfile '-'
