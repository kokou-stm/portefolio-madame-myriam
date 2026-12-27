import logging
import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import models
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .editorial import TRIBUNE_CIMA, TRIBUNE_OARA
from .lecture import contenu_lecture
from .forms import (
    ArticleForm,
    Code2FAForm,
    ConnexionForm,
    EmailAutoriseForm,
    MessageForm,
    PhotoForm,
    ReglagesAccueilForm,
    VideoForm,
)
from .models import (
    AppareilDeConfiance,
    Article,
    Chiffre,
    CodeSecurite2FA,
    Competence,
    Distinction,
    EmailAutorise,
    Experience,
    Formation,
    Message,
    Photo,
    Profil,
    Realisation,
    ReglagesAccueil,
    Rubrique,
    Video,
)

logger = logging.getLogger(__name__)


def _profil():
    return Profil.objects.first()


def accueil(request):
    reglages = (
        ReglagesAccueil.objects.select_related("tribune_une__rubrique").filter(pk=1).first()
        or ReglagesAccueil()
    )
    tribune = None
    if reglages.tribune_une and reglages.tribune_une.est_visible:
        tribune = reglages.tribune_une
    articles = Article.publies.select_related("rubrique")
    if tribune:
        articles = articles.exclude(pk=tribune.pk)
    return render(
        request,
        "cv/accueil.html",
        {
            "reglages": reglages,
            "tribune": tribune,
            "chiffres": Chiffre.objects.all(),
            "competences": Competence.objects.all(),
            "experiences": Experience.objects.all()[:3],
            "articles": articles[:3],
            "analyses": Article.publies.filter(rubrique__slug="tribunes").exists(),
            "tribune_cima": Article.publies.filter(slug=TRIBUNE_CIMA).first(),
        },
    )


def biographie(request):
    return render(
        request,
        "cv/biographie.html",
        {
            "chiffres": Chiffre.objects.all(),
        },
    )


def parcours(request):
    return render(
        request,
        "cv/parcours.html",
        {
            "experiences": Experience.objects.all(),
            "formations": Formation.objects.all(),
            "distinctions": Distinction.objects.all(),
            "competences": Competence.objects.all(),
        },
    )


def realisations(request):
    toutes = Realisation.objects.all()

    domaine = request.GET.get("domaine")
    domaines_valides = dict(Realisation.DOMAINES)
    if domaine not in domaines_valides:
        domaine = None

    return render(
        request,
        "cv/realisations.html",
        {
            "realisations": toutes.filter(domaine=domaine) if domaine else toutes,
            "domaines": [
                (cle, libelle)
                for cle, libelle in Realisation.DOMAINES
                if toutes.filter(domaine=cle).exists()
            ],
            "domaine_actif": domaine,
        },
    )


def engagements(request):
    return render(
        request,
        "cv/engagements.html",
        {
            "distinctions": Distinction.objects.all(),
            "tribune_cima": Article.publies.filter(slug=TRIBUNE_CIMA).first(),
        },
    )


def oara(request):
    if not settings.OARA_ACTIVE:
        raise Http404
    references = Article.publies.filter(slug__in=[TRIBUNE_OARA, TRIBUNE_CIMA])
    textes = {a.slug: a for a in references}
    return render(request, "cv/oara.html", {
        "tribune_oara": textes.get(TRIBUNE_OARA),
        "tribune_cima": textes.get(TRIBUNE_CIMA),
    })


def galerie(request):
    thematique_slug = request.GET.get("thematique")
    videos = Video.objects.all()
    if thematique_slug:
        videos = videos.filter(thematique=thematique_slug)

    shorts = [v for v in videos if v.est_short]
    videos_longues = [v for v in videos if not v.est_short]

    return render(
        request,
        "cv/galerie.html",
        {
            "photos": Photo.objects.all(),
            "videos": videos,
            "shorts": shorts,
            "videos_longues": videos_longues,
            "thematiques": Video.THEMATIQUES,
            "thematique_active": thematique_slug,
        },
    )


def publications(request):
    articles = Article.publies.select_related("rubrique")

    rubrique = None
    slug = request.GET.get("rubrique")
    if slug:
        rubrique = get_object_or_404(Rubrique, slug=slug)
        articles = articles.filter(rubrique=rubrique)

    une = None
    if not rubrique:
        une = articles.filter(a_la_une=True).first()
        if une:
            articles = articles.exclude(pk=une.pk)

    page = Paginator(articles, 9).get_page(request.GET.get("page"))

    return render(
        request,
        "cv/publications.html",
        {
            "une": une,
            "page": page,
            "rubriques": Rubrique.objects.filter(articles__in=Article.publies.all())
            .distinct(),
            "rubrique_active": rubrique,
        },
    )


def article(request, slug):
    article = get_object_or_404(
        Article.objects.select_related("rubrique"), slug=slug
    )
    if not article.est_visible and not request.user.is_staff:
        raise Http404

    # Réparer aussi les anciens liens de rubrique déjà enregistrés par des lecteurs.
    if article.rubrique and request.GET.get("rubrique") == article.rubrique.slug:
        return redirect(reverse("publications", query={"rubrique": article.rubrique.slug}))

    autres = Article.publies.exclude(pk=article.pk)
    if article.rubrique:
        meme_rubrique = autres.filter(rubrique=article.rubrique)
        autres = meme_rubrique if meme_rubrique.exists() else autres

    return render(
        request,
        "cv/article.html",
        {
            "article": article,
            "lecture": contenu_lecture(article),
            "est_tribune_oara": article.slug == TRIBUNE_OARA,
            "autres": autres[:3],
        },
    )


def contact(request):
    if settings.PREVISUALISATION and request.method == "POST":
        return HttpResponse(status=405)
    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Votre message a été enregistré pour le cabinet.",
            )
            return redirect(reverse("contact"))
    else:
        form = MessageForm()

    return render(request, "cv/contact.html", {
        "form": form, "notice": settings.CONTACT_NOTICE,
    })


COOKIE_APPAREIL = "appareil_confiance"
DUREE_APPAREIL = timezone.timedelta(days=90)


def _ip_client(request):
    """IP réelle du visiteur, même derrière Cloudflare / un proxy."""
    ip = request.META.get("HTTP_CF_CONNECTING_IP")
    if not ip:
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = xff.split(",")[0].strip() if xff else ""
    if not ip:
        ip = request.META.get("REMOTE_ADDR", "")
    return ip or ""


def robots_txt(request):
    """Fichier /robots.txt : autorise l'indexation et pointe vers le sitemap."""
    if settings.PREVISUALISATION:
        return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")
    lignes = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /espace-admin/",
        "Disallow: /connexion/",
        "Disallow: /admin/",
        "",
        f"Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lignes), content_type="text/plain")


def connexion_admin(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("admin_dashboard")

    if request.method == "POST":
        form = ConnexionForm(request.POST)
        if form.is_valid():
            saisie = form.cleaned_data["username"].strip()
            password = form.cleaned_data["password"]

            email_autorise = EmailAutorise.objects.filter(models.Q(email__iexact=saisie) | models.Q(nom_utilisateur__icontains=saisie)).first()
            if not email_autorise:
                user_found = User.objects.filter(models.Q(username__iexact=saisie) | models.Q(email__iexact=saisie)).first()
                if user_found and user_found.email:
                    email_autorise = EmailAutorise.objects.filter(email__iexact=user_found.email).first()

            if not email_autorise:
                messages.error(
                    request,
                    f"Accès refusé : L'adresse e-mail « {saisie} » n'est pas autorisée à se connecter."
                )
                return render(request, "cv/connexion.html", {"profil": _profil(), "form": form})

            user = authenticate(request, username=saisie, password=password)
            if user is None:
                user_obj = User.objects.filter(models.Q(email__iexact=saisie) | models.Q(username__iexact=saisie)).first()
                if user_obj:
                    user = authenticate(request, username=user_obj.username, password=password)

            if user is not None and user.is_staff:
                ip_actuelle = _ip_client(request)
                jeton_cookie = request.COOKIES.get(COOKIE_APPAREIL)
                appareil = None
                if jeton_cookie:
                    appareil = AppareilDeConfiance.objects.filter(
                        user=user, jeton=jeton_cookie
                    ).first()

                if (
                    appareil
                    and appareil.est_valide()
                    and appareil.adresse_ip == ip_actuelle
                ):
                    appareil.save()
                    login(request, user)
                    messages.success(
                        request,
                        f"Bienvenue {user.first_name or user.username}. "
                        "Appareil reconnu, connexion directe.",
                    )
                    return redirect("admin_dashboard")

                request.session["pending_2fa_ip"] = ip_actuelle
                request.session["pending_2fa_ua"] = request.META.get(
                    "HTTP_USER_AGENT", ""
                )[:300]

                import random
                code_digits = f"{random.randint(100000, 999999)}"
                expire_dt = timezone.now() + timezone.timedelta(minutes=10)

                code_obj = CodeSecurite2FA.objects.create(
                    user=user,
                    code=code_digits,
                    expire_le=expire_dt
                )

                try:
                    from django.core.mail import send_mail
                    dest_email = user.email or user.username
                    send_mail(
                        subject="[Sécurité] Nouvelle connexion à valider — Administration Myriam Dossou d'Almeida",
                        message=(
                            f"Bonjour,\n\n"
                            f"Une connexion à l'Espace Administration a été demandée depuis "
                            f"un nouvel appareil ou une nouvelle adresse (IP : {ip_actuelle or 'inconnue'}).\n\n"
                            f"Pour la valider, saisissez ce code de sécurité : {code_digits}\n\n"
                            f"Ce code est à usage unique et expire dans 10 minutes. "
                            f"Une fois validé, cet appareil sera reconnu et le code ne vous sera plus "
                            f"redemandé tant que vous vous connectez depuis le même appareil et la même adresse.\n\n"
                            f"Si vous n'êtes PAS à l'origine de cette connexion, ne communiquez ce code à "
                            f"personne et changez votre mot de passe sans tarder.\n\n"
                            f"Cordialement,\n"
                            f"Cabinet Myriam Dossou d'Almeida"
                        ),
                        from_email=None,
                        recipient_list=[dest_email],
                        fail_silently=True,
                    )
                except Exception:
                    pass

                request.session["pending_2fa_user_id"] = user.id
                request.session["pending_2fa_code_id"] = code_obj.id

                return redirect("connexion_2fa")
            else:
                messages.error(request, "Mot de passe incorrect ou accès non autorisé.")
    else:
        form = ConnexionForm()

    return render(request, "cv/connexion.html", {"profil": _profil(), "form": form})


def connexion_2fa(request):
    user_id = request.session.get("pending_2fa_user_id")
    code_id = request.session.get("pending_2fa_code_id")

    if not user_id or not code_id:
        messages.error(request, "Session 2FA expirée. Veuillez recommencer la connexion.")
        return redirect("connexion_admin")

    user = get_object_or_404(User, pk=user_id)
    code_obj = get_object_or_404(CodeSecurite2FA, pk=code_id, user=user)

    if not code_obj.est_valide():
        messages.error(request, "Le code de sécurité a expiré (durée 10 min). Veuillez vous reconnecter.")
        return redirect("connexion_admin")

    if request.method == "POST":
        form = Code2FAForm(request.POST)
        if form.is_valid():
            code_saisi = form.cleaned_data["code"].strip()
            if code_saisi == code_obj.code:
                code_obj.est_utilise = True
                code_obj.save()

                login(request, user)
                request.session.pop("pending_2fa_user_id", None)
                request.session.pop("pending_2fa_code_id", None)

                ip = request.session.pop("pending_2fa_ip", "") or _ip_client(request)
                ua = request.session.pop("pending_2fa_ua", "")
                jeton_cookie = request.COOKIES.get(COOKIE_APPAREIL)
                appareil = (
                    AppareilDeConfiance.objects.filter(
                        user=user, jeton=jeton_cookie
                    ).first()
                    if jeton_cookie
                    else None
                )
                if appareil:
                    appareil.adresse_ip = ip or appareil.adresse_ip
                    appareil.user_agent = ua or appareil.user_agent
                    appareil.expire_le = timezone.now() + DUREE_APPAREIL
                    appareil.save()
                    jeton = appareil.jeton
                else:
                    jeton = secrets.token_urlsafe(32)
                    AppareilDeConfiance.objects.create(
                        user=user,
                        jeton=jeton,
                        adresse_ip=ip or "0.0.0.0",
                        user_agent=ua,
                        expire_le=timezone.now() + DUREE_APPAREIL,
                    )

                messages.success(
                    request,
                    f"Authentification réussie ! Bienvenue {user.first_name or user.username} "
                    "dans votre espace d'administration. Cet appareil est désormais reconnu.",
                )
                reponse = redirect("admin_dashboard")
                reponse.set_cookie(
                    COOKIE_APPAREIL,
                    jeton,
                    max_age=int(DUREE_APPAREIL.total_seconds()),
                    httponly=True,
                    samesite="Lax",
                    secure=not settings.DEBUG,
                )
                return reponse
            else:
                messages.error(request, "Code de sécurité à 6 chiffres incorrect.")
    else:
        form = Code2FAForm()

    return render(
        request,
        "cv/connexion_2fa.html",
        {
            "profil": _profil(),
            "form": form,
            "user_email": user.email or user.username,
            "active_code": code_obj.code,
        },
    )


def deconnexion_admin(request):
    logout(request)
    messages.info(request, "Vous avez été déconnectée avec succès.")
    return redirect("accueil")


@staff_member_required(login_url="connexion_admin")
def admin_dashboard(request):
    articles = Article.objects.select_related("rubrique").all()
    messages_recus = Message.objects.all().order_by("-envoye_le")[:10]
    videos = Video.objects.all()
    photos = Photo.objects.all()
    emails_autorises = EmailAutorise.objects.all()
    appareils = AppareilDeConfiance.objects.select_related("user").all()
    jeton_actuel = request.COOKIES.get(COOKIE_APPAREIL)

    nb_total = articles.count()
    nb_publies = articles.filter(statut=Article.PUBLIE).count()
    nb_brouillons = articles.filter(statut=Article.BROUILLON).count()
    nb_messages = Message.objects.count()

    return render(
        request,
        "cv/admin_dashboard.html",
        {
            "profil": _profil(),
            "articles": articles,
            "messages_recus": messages_recus,
            "videos": videos,
            "photos": photos,
            "emails_autorises": emails_autorises,
            "appareils": appareils,
            "jeton_actuel": jeton_actuel,
            "nb_total": nb_total,
            "nb_publies": nb_publies,
            "nb_brouillons": nb_brouillons,
            "nb_messages": nb_messages,
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_accueil(request):
    reglages = ReglagesAccueil.charger()
    if request.method == "POST":
        form = ReglagesAccueilForm(request.POST, instance=reglages)
        if form.is_valid():
            form.save()
            messages.success(request, "L'accueil a été mis à jour.")
            return redirect("admin_accueil")
    else:
        form = ReglagesAccueilForm(instance=reglages)

    pages_site = [
        ("Accueil", reverse("accueil")),
        ("Actualités", reverse("publications")),
        ("Réalisations", reverse("realisations")),
        ("Engagements", reverse("engagements")),
        ("Galerie", reverse("galerie")),
        ("Biographie", reverse("biographie")),
        ("Parcours", reverse("parcours")),
        ("Contact", reverse("contact")),
    ]
    return render(
        request,
        "cv/admin_accueil.html",
        {
            "profil": _profil(),
            "form": form,
            "pages_site": pages_site,
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_email_autorise_creer(request):
    if request.method == "POST":
        form = EmailAutoriseForm(request.POST)
        if form.is_valid():
            email_obj = form.save()
            email_str = email_obj.email.strip().lower()

            user_obj = User.objects.filter(models.Q(email__iexact=email_str) | models.Q(username__iexact=email_str)).first()
            if not user_obj:
                user_obj = User.objects.create_user(
                    username=email_str,
                    email=email_str,
                    password="Myd#urHt%H^PAtEuzF!G",
                    is_staff=True,
                    first_name=email_obj.nom_utilisateur or email_str.split("@")[0]
                )
            else:
                user_obj.is_staff = True
                user_obj.save()

            messages.success(request, f"L'adresse e-mail « {email_str} » a été ajoutée aux autorisations 2FA.")
            return redirect("admin_dashboard")
    else:
        form = EmailAutoriseForm()

    return render(
        request,
        "cv/admin_email_autorise_form.html",
        {
            "profil": _profil(),
            "form": form,
            "titre_page": "Autoriser un nouvel e-mail (Whitelist 2FA)",
            "bouton_action": "Autoriser l'accès",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_email_autorise_supprimer(request, pk):
    email_obj = get_object_or_404(EmailAutorise, pk=pk)
    if request.method == "POST":
        email_str = email_obj.email
        email_obj.delete()
        messages.success(request, f"L'adresse e-mail « {email_str} » a été retirée des accès autorisés.")
    return redirect("admin_dashboard")


@staff_member_required(login_url="connexion_admin")
def admin_appareil_supprimer(request, pk):
    """Révoque un appareil de confiance : un code sera redemandé à sa
    prochaine connexion."""
    appareil = get_object_or_404(AppareilDeConfiance, pk=pk)
    if request.method == "POST":
        libelle = f"{appareil.appareil_lisible} ({appareil.adresse_ip})"
        appareil.delete()
        messages.success(
            request,
            f"Appareil révoqué : {libelle}. Un code de validation sera redemandé "
            "à la prochaine connexion depuis cet appareil.",
        )
    return redirect("admin_dashboard")


@staff_member_required(login_url="connexion_admin")
def admin_article_creer(request):
    if request.method == "POST":
        form = ArticleForm(request.POST, request.FILES)
        if form.is_valid():
            article = form.save()
            messages.success(
                request,
                f"La publication « {article.titre} » a été enregistrée "
                f"({'Publiée' if article.statut == Article.PUBLIE else 'Brouillon'}).",
            )
            return redirect("admin_dashboard")
    else:
        form = ArticleForm()

    return render(
        request,
        "cv/admin_article_form.html",
        {
            "profil": _profil(),
            "form": form,
            "titre_page": "Nouvel événement / publication",
            "bouton_action": "Publier / Enregistrer",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_article_modifier(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == "POST":
        form = ArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            article = form.save()
            messages.success(request, f"La publication « {article.titre} » a bien été mise à jour.")
            return redirect("admin_dashboard")
    else:
        form = ArticleForm(instance=article)

    return render(
        request,
        "cv/admin_article_form.html",
        {
            "profil": _profil(),
            "form": form,
            "article": article,
            "titre_page": f"Modifier : {article.titre}",
            "bouton_action": "Enregistrer les modifications",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_article_supprimer(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == "POST":
        article.statut = Article.BROUILLON
        article.save(update_fields=["statut", "modifie_le"])
        messages.success(
            request,
            f"La publication « {article.titre} » a été retirée du site et "
            "conservée dans les brouillons.",
        )
    return redirect("admin_dashboard")


@staff_member_required(login_url="connexion_admin")
def admin_article_reactiver(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method == "POST":
        article.statut = Article.PUBLIE
        article.save(update_fields=["statut", "modifie_le"])
        messages.success(request, f"La publication « {article.titre} » est de nouveau en ligne.")
    return redirect("admin_dashboard")


def _journaliser_refus_video(request, form):
    """Trace un formulaire vidéo refusé : l'envoi échoue souvent loin de nous."""
    envoi = request.FILES.get("fichier")
    logger.warning(
        "Vidéo refusée (utilisateur %s, fichier %s, %s octets) : %s",
        request.user.get_username(),
        envoi.name if envoi else "aucun",
        envoi.size if envoi else 0,
        form.errors.as_json(),
    )


@staff_member_required(login_url="connexion_admin")
def admin_video_creer(request):
    if request.method == "POST":
        form = VideoForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save()
            messages.success(request, f"La vidéo « {video.titre} » a été ajoutée à la galerie.")
            return redirect("admin_dashboard")
        _journaliser_refus_video(request, form)
    else:
        form = VideoForm()

    return render(
        request,
        "cv/admin_video_form.html",
        {
            "profil": _profil(),
            "form": form,
            "titre_page": "Ajouter une vidéo à la galerie",
            "bouton_action": "Ajouter la vidéo",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_video_modifier(request, pk):
    video = get_object_or_404(Video, pk=pk)
    if request.method == "POST":
        form = VideoForm(request.POST, request.FILES, instance=video)
        if form.is_valid():
            video = form.save()
            messages.success(request, f"La vidéo « {video.titre} » a bien été mise à jour.")
            return redirect("admin_dashboard")
        _journaliser_refus_video(request, form)
    else:
        form = VideoForm(instance=video)

    return render(
        request,
        "cv/admin_video_form.html",
        {
            "profil": _profil(),
            "form": form,
            "video": video,
            "titre_page": f"Modifier la vidéo : {video.titre}",
            "bouton_action": "Enregistrer les modifications",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_video_supprimer(request, pk):
    video = get_object_or_404(Video, pk=pk)
    if request.method == "POST":
        titre = video.titre
        video.delete()
        messages.success(request, f"La vidéo « {titre} » a été retirée de la galerie.")
    return redirect("admin_dashboard")


@staff_member_required(login_url="connexion_admin")
def admin_photo_creer(request):
    if request.method == "POST":
        form = PhotoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "La photo a été ajoutée à la galerie.")
            return redirect("admin_dashboard")
    else:
        form = PhotoForm()

    return render(
        request,
        "cv/admin_photo_form.html",
        {
            "profil": _profil(),
            "form": form,
            "titre_page": "Téléverser / Ajouter une photo",
            "bouton_action": "Ajouter la photo",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_photo_modifier(request, pk):
    photo = get_object_or_404(Photo, pk=pk)
    if request.method == "POST":
        form = PhotoForm(request.POST, request.FILES, instance=photo)
        if form.is_valid():
            form.save()
            messages.success(request, "La photo a bien été mise à jour.")
            return redirect("admin_dashboard")
    else:
        form = PhotoForm(instance=photo)

    return render(
        request,
        "cv/admin_photo_form.html",
        {
            "profil": _profil(),
            "form": form,
            "photo": photo,
            "titre_page": "Modifier la photo de galerie",
            "bouton_action": "Enregistrer les modifications",
        },
    )


@staff_member_required(login_url="connexion_admin")
def admin_photo_supprimer(request, pk):
    photo = get_object_or_404(Photo, pk=pk)
    if request.method == "POST":
        photo.delete()
        messages.success(request, "La photo a été retirée de la galerie.")
    return redirect("admin_dashboard")


def page_not_found(request, exception=None):
    """Page d'erreur 404 personnalisée."""
    return render(request, "404.html", {"profil": _profil()}, status=404)


def server_error(request):
    """Page d'erreur 500 personnalisée."""
    return render(request, "500.html", {"profil": _profil()}, status=500)


