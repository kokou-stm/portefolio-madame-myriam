#!/usr/bin/env bash
set -euo pipefail

mkdir -p "${DJANGO_DATA_DIR:-.}/media"

if [ -z "${EMAIL_HOST_USER:-}" ] || [ -z "${EMAIL_HOST_PASSWORD:-}" ]; then
  echo "⚠ ALERTE : EMAIL_HOST_USER / EMAIL_HOST_PASSWORD absents."
  echo "  Les codes de validation 2FA ne partiront pas. Vérifier les secrets GitHub."
else
  echo "✓ Identifiants SMTP présents (expéditeur : ${EMAIL_HOST_USER})"
fi

echo "→ Migrations"
python manage.py migrate --noinput

echo "→ Amorçage (sans effet si le contenu existe déjà)"
python manage.py initialiser

echo "→ Démarrage de Gunicorn"
exec gunicorn config.wsgi:application \
  --bind=0.0.0.0:"${PORT:-8000}" \
  --workers 2 \
  --threads 4 \
  --timeout 120 \
  --access-logfile '-' \
  --error-logfile '-'
