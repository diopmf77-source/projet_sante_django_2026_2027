"""
Importe les établissements de santé de la commune de Thiès depuis OpenStreetMap.

Emplacement : mon_application/management/commands/importer_etablissements.py
Lancement   : python manage.py importer_etablissements
"""
import json
import urllib.parse
import urllib.request

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError

from mon_application.models import Categorie, Commune, Etablissement

# --- À ADAPTER si besoin ---------------------------------------------------
CHAMP_NOM = "nom"
CHAMP_CATEGORIE = "categorie"
CHAMP_GEOM = "geom"

# Emprise approximative de la commune de Thiès : sud, ouest, nord, est
BBOX = (14.74, -16.99, 14.84, -16.88)

CATEGORIES = {
    "hospital": "Hôpital",
    "clinic": "Clinique",
    "doctors": "Cabinet médical",
    "pharmacy": "Pharmacie",
    "health_post": "Poste de santé",
    "centre": "Centre de santé",
}
# ---------------------------------------------------------------------------

OVERPASS_URLS = (
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def construire_requete():
    s, w, n, e = BBOX
    b = f"({s},{w},{n},{e})"
    return f"""
    [out:json][timeout:60];
    (
      nwr["amenity"="hospital"]{b};
      nwr["amenity"="clinic"]{b};
      nwr["amenity"="doctors"]{b};
      nwr["amenity"="pharmacy"]{b};
      nwr["healthcare"]{b};
    );
    out center;
    """


def deduire_categorie(tags):
    amenity = tags.get("amenity", "")
    healthcare = tags.get("healthcare", "")
    nom = tags.get("name", "").lower()
    if "centre de santé" in nom or healthcare == "centre":
        return CATEGORIES["centre"]
    if "poste de santé" in nom or healthcare == "health_post":
        return CATEGORIES["health_post"]
    return CATEGORIES.get(amenity) or CATEGORIES.get(healthcare) or "Autre structure de santé"


def rechercher_via_nominatim():
    query = urllib.parse.urlencode({
        "q": "hôpital clinique pharmacie Thies Senegal",
        "format": "jsonv2",
        "limit": 50,
    })
    req = urllib.request.Request(
        f"{NOMINATIM_URL}?{query}",
        headers={
            "User-Agent": "etudiant-geomatique-thies/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        return [
            {
                "tags": {"name": item["display_name"].split(",")[0]},
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
            }
            for item in json.load(response)
        ]


class Command(BaseCommand):
    help = "Importe les structures de santé de Thiès depuis OpenStreetMap"

    def handle(self, *args, **options):
        self.stdout.write("Téléchargement des données OpenStreetMap...")
        data = urllib.parse.urlencode({"data": construire_requete()}).encode()
        elements = None
        for url in OVERPASS_URLS:
            req = urllib.request.Request(
                url,
                data=data,
                headers={"User-Agent": "etudiant-geomatique-thies/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as response:
                    payload = json.load(response)
                    elements = payload.get("elements") if isinstance(payload, dict) else None
                    break
            except (
                urllib.error.URLError,
                urllib.error.HTTPError,
                json.JSONDecodeError,
            ) as exc:
                self.stderr.write(f"Échec auprès de {url}: {exc}")
        if elements is None:
            try:
                self.stdout.write("Tentative avec le service de recherche Nominatim...")
                elements = rechercher_via_nominatim()
            except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
                raise CommandError(
                    f"Impossible de télécharger les établissements depuis OpenStreetMap : {exc}"
                )
        if elements is None:
            raise CommandError(
                "Impossible de télécharger les établissements depuis OpenStreetMap."
            )

        crees = existants = ignores = 0
        for el in elements:
            tags = el.get("tags", {})
            nom = tags.get("name")
            center = el.get("center", {})
            lat = el.get("lat", center.get("lat"))
            lon = el.get("lon", center.get("lon"))
            if not nom or lat is None or lon is None:
                ignores += 1
                continue

            commune, _ = Commune.objects.get_or_create(nom="Thiès")
            categorie, _ = Categorie.objects.get_or_create(
                nom=deduire_categorie(tags)
            )
            _, created = Etablissement.objects.update_or_create(
                nom=nom,
                defaults={
                    "categorie": categorie.nom,
                    "commune": commune,
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "geom": Point(float(lon), float(lat), srid=4326),
                },
            )
            if created:
                crees += 1
            else:
                existants += 1

        self.stdout.write(self.style.SUCCESS(
            f"Terminé : {crees} créés, {existants} déjà présents, {ignores} ignorés (sans nom ou sans position)."
        ))
