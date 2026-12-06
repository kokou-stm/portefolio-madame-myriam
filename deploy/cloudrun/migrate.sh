#!/usr/bin/env bash
set -euo pipefail

echo "→ Migrations"
python manage.py migrate --noinput

echo "→ Amorçage (sans effet si le contenu existe déjà)"
python manage.py initialiser

echo "→ Retrait des articles de démonstration"
python manage.py purger_demo --rubriques
