"""Contrôles de non-régression du site public et de l'isolation de la prévisualisation."""

import json
import re
from datetime import timedelta
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .editorial import TRIBUNE_OARA
from .models import Article, Message, Photo, Profil, ReglagesAccueil, Rubrique, Video
from .visuels import preparer, variantes_de


@override_settings(OARA_ACTIVE=True)
class CorrectionsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.profil = Profil.objects.create(nom="Myriam Dossou d'Almeida", titre="Assurance")
        cls.tribunes = Rubrique.objects.create(nom="Tribunes")
        cls.texte = Article.objects.create(
            rubrique=cls.tribunes, titre="Sujets de réflexion", slug=TRIBUNE_OARA,
            chapo="Un résumé éditable.", contenu="Une **contribution**.",
            statut=Article.PUBLIE,
        )

    def test_public_un_titre_une_description_et_une_carte_par_page(self):
        pages = ["accueil", "biographie", "parcours", "realisations", "engagements",
                 "publications", "galerie", "contact", "oara"]
        descriptions, images = set(), set()
        for page in pages:
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "<h1", count=1)
                self.assertContains(response, 'id="contenu"')
                self.assertContains(response, 'aria-controls="menu"')
                self.assertNotContains(response, "noindex")
                contenu = response.content.decode()
                descriptions.add(re.search(r'name="description" content="([^"]+)"', contenu)[1])
                images.add(re.search(r'property="og:image" content="([^"]+)"', contenu)[1])
        self.assertEqual(len(descriptions), len(pages))
        self.assertEqual(len(images), len(pages))

    def test_reglages_accueil_conserves(self):
        ReglagesAccueil.objects.create(
            presentation_courte="Résumé fourni par le cabinet.",
            tribune_une=self.texte, afficher_actualites=False, afficher_expertise=False,
        )
        response = self.client.get("/")
        self.assertContains(response, "Résumé fourni par le cabinet.")
        self.assertContains(response, self.texte.titre, count=1)
        self.assertNotContains(response, 'id="expertises"')
        self.assertNotContains(response, 'href="/#expertises"')
        self.assertNotContains(response, 'class="recent wrap"')

    def test_retour_a_la_rubrique(self):
        lien = reverse("publications") + "?rubrique=tribunes"
        self.assertContains(self.client.get(self.texte.get_absolute_url()), f'href="{lien}"')
        self.assertRedirects(self.client.get(self.texte.get_absolute_url() + "?rubrique=tribunes"), lien)

    def test_carte_dynamique_et_json_valide(self):
        self.texte.titre = 'Nouvelle édition "Togo" & </script>'
        self.texte.save()
        page = self.client.get(self.texte.get_absolute_url()).content.decode()
        graphe = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page)[1])
        item = graphe["@graph"][-1]
        self.assertEqual(item["@type"], "Article")
        self.assertEqual(item["headline"], self.texte.titre)
        self.assertEqual(item["author"]["@id"], graphe["@graph"][0]["@id"])
        self.assertIn('content="Un résumé éditable."', page)
        self.assertNotIn("partage/risques", page)

    def test_oara_avec_et_sans_publication_visible(self):
        self.assertContains(self.client.get("/oara/"), self.texte.get_absolute_url())
        self.assertContains(self.client.get("/sitemap.xml"), "/oara/")
        for statut, date in [(Article.BROUILLON, timezone.now()),
                             (Article.PUBLIE, timezone.now() + timedelta(days=5))]:
            self.texte.statut, self.texte.publie_le = statut, date
            self.texte.save()
            self.assertNotContains(self.client.get("/oara/"), self.texte.get_absolute_url())
            self.assertEqual(self.client.get(self.texte.get_absolute_url() + "?rubrique=tribunes").status_code, 404)

    def test_oara_informatif_sans_collecte(self):
        self.assertContains(self.client.get("/"), 'href="/oara/"')
        self.assertContains(self.client.get(self.texte.get_absolute_url()), 'href="/oara/"')
        page = self.client.get("/oara/")
        self.assertContains(page, "Aucune enquête n’est ouverte")
        self.assertNotContains(page, "<form")

    @override_settings(OARA_ACTIVE=False)
    def test_oara_desactivable(self):
        self.assertEqual(self.client.get("/oara/").status_code, 404)
        for chemin in ("/", "/sitemap.xml", self.texte.get_absolute_url()):
            self.assertNotContains(self.client.get(chemin), "/oara/")

    def test_naviguer_sans_appel_youtube_et_sans_modifier_article(self):
        Video.objects.create(titre="Extrait", youtube_url="https://youtu.be/iHfYnoCq7Ec")
        source = 'Avant.\n\n<iframe src="https://www.youtube.com/embed/iHfYnoCq7Ec?start=5"></iframe>\n\nAprès.'
        self.texte.contenu = source
        self.texte.save()
        for chemin in ("/galerie/", self.texte.get_absolute_url()):
            response = self.client.get(chemin)
            self.assertNotContains(response, "<iframe")
            self.assertNotContains(response, "i.ytimg.com")
            self.assertContains(response, "www.youtube-nocookie.com/embed/iHfYnoCq7Ec")
        self.assertContains(response, "start=5")
        self.assertContains(response, "Après.")
        self.texte.refresh_from_db()
        self.assertEqual(self.texte.contenu, source)

    def test_photo_sans_legende_affiche_description_et_preserve_original(self):
        photo = Photo.objects.create(image="galerie/myriam-dossou-dalmeida-portrait-bleu.webp")
        response = self.client.get("/galerie/")
        self.assertContains(response, "tenue bleue")
        self.assertContains(response, f'data-src="{photo.src}"')
        self.assertContains(response, f'href="{photo.src}"')
        self.assertNotContains(response, 'alt="Photo"')
        self.assertContains(response, '<dialog class="lightbox"')

    @override_settings(CONTACT_NOTICE="Modalités d’exercice des droits.")
    def test_formulaire_reel_conserve_csrf_et_notice(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get("/contact/")
        self.assertContains(response, "Modalités d’exercice des droits.")
        self.assertNotContains(response, "data-essai")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertEqual(client.post("/contact/", {}).status_code, 403)

    @override_settings(PREVISUALISATION=True)
    def test_formulaire_apercu_ne_stocke_rien(self):
        self.assertContains(self.client.get("/contact/"), "data-essai")
        self.assertContains(self.client.get("/"), "noindex")
        self.assertContains(self.client.get("/robots.txt"), "Disallow: /")
        response = self.client.post("/contact/", {
            "nom": "Exemple", "email": "exemple@example.org", "objet": "Essai", "contenu": "Test"
        })
        self.assertEqual(response.status_code, 405)
        self.assertFalse(Message.objects.exists())

    def test_derives_webp_apres_validation_et_repli_sur_original(self):
        with TemporaryDirectory() as repertoire, self.settings(MEDIA_ROOT=repertoire):
            flux = BytesIO()
            Image.new("RGB", (840, 480)).save(flux, format="PNG")
            with self.captureOnCommitCallbacks(execute=True):
                self.texte.image = SimpleUploadedFile("test.png", flux.getvalue(), "image/png")
                self.texte.save()
            fichier = self.texte.image
            self.addCleanup(cache.clear)
            variantes = variantes_de(fichier)
            self.assertIn("400w", variantes["srcset"])
            self.assertIn("720w", variantes["srcset"])
            preparer(fichier)
            self.assertEqual(variantes_de(fichier), variantes)
            with fichier.storage.open(fichier.name) as original:
                self.assertEqual(original.read(), flux.getvalue())
            for adresse in ("/", "/actualites/", self.texte.get_absolute_url()):
                response = self.client.get(adresse)
                self.assertContains(response, "image/webp")
                self.assertContains(response, fichier.url)


    @override_settings(CONTACT_NOTICE="")
    def test_alerte_deploiement_sans_notice(self):
        from .checks import verifier_notice

        self.assertEqual(verifier_notice(None)[0].id, "cv.W001")
        with self.settings(CONTACT_NOTICE="Texte validé pour le test."):
            self.assertEqual(verifier_notice(None), [])

    @override_settings(MIDDLEWARE=["cv.apercu.LectureSeule", *settings.MIDDLEWARE])
    def test_apercu_bloque_edition_et_ecriture(self):
        client = Client()
        for chemin in ["/admin/", "/connexion/", "/espace-admin/", "/deconnexion/"]:
            self.assertEqual(client.get(chemin).status_code, 404)
        for methode in [client.post, client.put, client.delete]:
            response = methode("/contact/")
            self.assertEqual(response.status_code, 405)
            self.assertIn("noindex", response.headers["X-Robots-Tag"])
        self.assertFalse(Message.objects.exists())

    def test_copie_editoriale_privee_sans_messages(self):
        Message.objects.create(nom="Test", email="test@example.org", objet="Demande", contenu="Privé")
        with TemporaryDirectory() as d:
            root = Path(d)
            media = root / "media"
            media.mkdir()
            (media / "original.jpg").write_bytes(b"original")
            with self.settings(DONNEES_PERSISTANTES=root, MEDIA_ROOT=media):
                call_command("sauvegarder_contenus", stdout=StringIO())
                path = root / ".sauvegardes/avant-oara.zip"
                before = path.read_bytes()
                with ZipFile(path) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.read("media/original.jpg"), b"original")
                    data = json.loads(z.read("contenus.json"))
                    models = {entry["model"] for entry in data}
                    self.assertIn("cv.article", models)
                    self.assertNotIn("cv.message", models)
                    self.assertNotIn("auth.user", models)
                (media / "original.jpg").write_bytes(b"version suivante")
                call_command("sauvegarder_contenus", stdout=StringIO())
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(self.client.get("/media/.sauvegardes/avant-oara.zip").status_code, 404)

    def test_portrait_institutionnel_conserve(self):
        self.assertContains(self.client.get("/biographie/"), "myriam-dossou-dalmeida-portrait-institutionnel.")
