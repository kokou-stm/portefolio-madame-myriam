# Site public et espace OARA

## Mise en service

Le service Render est décrit dans `render.yaml` et démarre avec `startup.sh`. Vérifier le service rattaché au domaine, la branche de déploiement et les sauvegardes du fournisseur. Le dépôt contient aussi des configurations Azure et Cloud Run indépendantes. Le statut du site s’établit sur le domaine public.

- Conserver le disque persistant et `DJANGO_DATA_DIR`, le raccordement PostgreSQL, les paramètres HTTPS et la configuration d’authentification. Garder les secrets dans la configuration de l’hébergeur.
- `OARA_ACTIVE` vaut 1 par défaut. La valeur 0 masque la page, les liens et l’entrée du plan XML après redémarrage. Les tribunes restent disponibles. Aucun questionnaire ni fichier de répondants n’est créé.
- Le contact conserve son formulaire Django avec CSRF et validation de saisie. Les messages sont consultables dans l’administration. `CONTACT_NOTICE` complète les informations affichées sur la collecte. Y placer le texte validé sur le responsable, le fondement, les destinataires, la durée, les transferts éventuels et les droits. `manage.py check --deploy` signale son absence par `cv.W001`. La politique effective de conservation doit être gérée séparément.
- Le mode local `config.previsualisation` utilise une base de démonstration privée, interdit l’édition et les envois et bloque l’indexation. Le déploiement utilise `config.settings`. Les répertoires de test et de sauvegarde sont exclus du dépôt et du contexte Docker.

## Sauvegarde éditoriale

Au premier démarrage de cette version sur un disque configuré, `manage.py sauvegarder_contenus` vérifie la présence d’un profil et enregistre une copie dans `$DJANGO_DATA_DIR/.sauvegardes/avant-oara.zip`, hors des médias servis. Le fichier est vérifié avant renommage et conservé aux redémarrages. Contrôler la ligne « Sauvegarde éditoriale privée vérifiée » dans le journal du premier démarrage. Le lot ne comporte aucune migration supplémentaire.

L’archive comprend une fixture Django des contenus, dont les brouillons, et les médias locaux, hors dérivés et liens symboliques. Garder cette copie confidentielle. Comptes, codes de connexion, messages, sessions et secrets en sont exclus. Maintenir en complément les sauvegardes de la base et du disque chez l’hébergeur. En présence de la copie, le démarrage conserve les comptes et les données existants sans relancer l’amorçage.

Pour tester la restauration, travailler sur un poste autorisé avec les sources de la version sauvegardée, un répertoire de données vide, une base distincte et sans courrier sortant. Vérifier l’archive privée puis en extraire les médias dans le répertoire de test. Appliquer les migrations et exécuter `python manage.py loaddata /chemin/prive/contenus.json` sur cette seule base de test. Comparer les publications, les liens, les médias et les réglages. Ne pas restaurer par-dessus une base en activité.

## Entretien

- Les vues publiques utilisent `templates/cv/`, `templates/base.html`, `static/css/corrections.css` et `static/js/`. Modifier les sources de `static/` puis exécuter `collectstatic` à la construction.
- `cv/editorial.py` contient les références des tribunes, les textes alternatifs de secours et les cartes de partage. Les légendes du CMS restent prioritaires. Actualiser les références lors d’un changement d’adresse et les cartes en cas de changement de titre ou de photographie.
- `cv/templatetags/site_public.py` produit le balisage de partage et le JSON-LD. `cv/lecture.py` adapte les lecteurs YouTube reconnus au moment de la lecture. Les sources éditoriales ne sont pas modifiées. Réserver l’édition Markdown et HTML aux personnes habilitées.
- `manage.py preparer_images` génère les dérivés WebP des médias existants. Les nouveaux envois sont traités après validation de la transaction. Le cache utilise le nom de fichier. Attribuer un nom distinct à chaque remplacement. Surveiller l’espace disponible.

## Vérification et retour arrière

Sur une base isolée, exécuter `python manage.py test` et `python manage.py makemigrations --check --dry-run`. Vérifier la page d’accueil, le portrait de biographie, les filtres, le retour aux rubriques, la galerie, le contact, l’espace OARA, les métadonnées et le plan de site. Ne soumettre aucun formulaire réel lors des contrôles publics.

En cas d’anomalie, rétablir la version applicative précédente et ses fichiers statiques en conservant les connexions à la base et au disque. Le dernier état du code avant ce lot est `671df40`. Préserver tout nouvel ajout. Pour un retrait limité à la présentation de l’Observatoire, préférer le réglage `OARA_ACTIVE=0`.
