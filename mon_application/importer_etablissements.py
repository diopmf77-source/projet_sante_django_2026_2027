import json
import urllib.parse
import urllib.request

from django.core.management.base import BaseCommand

from mon_application.models import Etablissement

# sud, ouest, nord, est (emprise approximative de Thiès)
BBOX = (14.74, -16.99, 14.84, -16.88)

CATEGORIES = {
    "hospital": "Hôpital",
    "clinic": "Clinique",
    "doctors": "Cabinet médical",
    "pharmacy": "Pharmacie",
    "health_post": "Poste de santé",
    "centre": "Centre de santé",
}

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def construire_requete():
    s, w, n, e = BBOX
    b = f"({s},{w},{n},{e})"
    return f"""
    [out:json][timeout:60];
    (
      nwr["amenity"~"hospital|clinic|doctors|pharmacy"]{b};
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


def detecter_champs():
    """Repère le champ géométrique ou les champs latitude/longitude du modèle."""
    champs = {f.name: f for f in Etablissement._meta.get_fields() if hasattr(f, "column")}
    geom = next((n for n, f in champs.items() if hasattr(f, "geom_type")), None)
    lat = next((n for n in champs if n.lower() in ("latitude", "lat")), None)
    lon = next((n for n in champs if n.lower() in ("longitude", "lon", "lng", "long")), None)
    return geom, lat, lon


class Command(BaseCommand):
    help = "Importe les structures de santé de Thiès depuis OpenStreetMap"

    def handle(self, *args, **options):
        geom, champ_lat, champ_lon = detecter_champs()
        if geom:
            from django.contrib.gis.geos import Point  # nécessite GDAL
            self.stdout.write(f"Champ géométrique détecté : {geom}")
        elif champ_lat and champ_lon:
            self.stdout.write(f"Champs de coordonnées détectés : {champ_lat}, {champ_lon}")
        else:
            self.stdout.write("Aucun champ de position dans le modèle : seuls nom et catégorie seront importés.")

        self.stdout.write("Téléchargement des données OpenStreetMap...")
        data = urllib.parse.urlencode({"data": construire_requete()}).encode()
        req = urllib.request.Request(OVERPASS_URL, data=data, headers={"User-Agent": "etudiant-geomatique-thies/1.0"})
        with urllib.request.urlopen(req, timeout=90) as r:
            elements = json.load(r)["elements"]

        crees = existants = ignores = 0
        for el in elements:
            tags = el.get("tags", {})
            nom = tags.get("name")
            lat = el.get("lat") or el.get("center", {}).get("lat")
            lon = el.get("lon") or el.get("center", {}).get("lon")
            if not nom:
                ignores += 1
                continue

            defaults = {}
            if geom and lat is not None:
                defaults[geom] = Point(lon, lat, srid=4326)
            elif champ_lat and champ_lon and lat is not None:
                defaults[champ_lat] = lat
                defaults[champ_lon] = lon

            _, created = Etablissement.objects.get_or_create(
                nom=nom, categorie=deduire_categorie(tags), defaults=defaults
            )
            if created:
                crees += 1
            else:
                existants += 1

        self.stdout.write(self.style.SUCCESS(
            f"Terminé : {crees} créés, {existants} déjà présents, {ignores} ignorés (sans nom)."
        ))