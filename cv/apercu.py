"""Garde-fous chargés exclusivement par config.previsualisation."""
from django.http import HttpResponse, HttpResponseNotAllowed


class LectureSeule:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in ("GET", "HEAD"):
            response = HttpResponseNotAllowed(["GET", "HEAD"])
        elif request.path.startswith(("/admin", "/connexion", "/espace-admin", "/deconnexion")):
            response = HttpResponse(status=404)
        else:
            response = self.get_response(request)
        response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        response["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-src https://www.youtube-nocookie.com; connect-src 'none'; "
            "form-action 'none'; object-src 'none'; base-uri 'none'"
        )
        return response
