from pathlib import Path

from django.contrib.gis.gdal import DataSource
from django.contrib.gis.geos import GEOSGeometry
from django.core.management.base import CommandError
from django.db import transaction

from mon_application.models import Commune, Etablissement

COMMUNE_SHAPEFILE = (
    Path(__file__).parent
    / "data"
    / "Com_dept_Thies"
    / "Limites_communes_thies.shp"
)


def _same_polygon(left, right):
    projected_left = left.clone()
    projected_right = right.clone()
    if projected_left.srid != 32628:
        projected_left.transform(32628)
    if projected_right.srid != 32628:
        projected_right.transform(32628)

    reference_area = max(projected_left.area, projected_right.area, 1)
    return (
        projected_left.sym_difference(projected_right).area
        <= reference_area * 1e-9
    )


def importer_communes():
    if not COMMUNE_SHAPEFILE.is_file():
        raise CommandError(f"Shapefile des communes introuvable : {COMMUNE_SHAPEFILE}")

    source = DataSource(str(COMMUNE_SHAPEFILE))
    if len(source) != 1:
        raise CommandError(
            f"Le shapefile doit contenir une seule couche (trouvé : {len(source)})."
        )

    layer = source[0]
    if "NOM_COMM" not in layer.fields:
        raise CommandError("Le champ NOM_COMM est absent du shapefile des communes.")

    created = updated = 0
    with transaction.atomic():
        for feature in layer:
            name = (feature.get("NOM_COMM") or "").strip()
            if not name or feature.geom is None or feature.geom.srs is None:
                raise CommandError(
                    "Le shapefile contient une commune sans nom, géométrie ou système de coordonnées."
                )

            polygon = GEOSGeometry(
                feature.geom.wkb,
                srid=feature.geom.srs.srid,
            )
            if polygon.srid != 4326:
                polygon.transform(4326)
            if polygon.geom_type != "Polygon" or not polygon.valid:
                raise CommandError(f"Géométrie polygonale invalide pour {name}.")

            matching = [
                commune
                for commune in Commune.objects.exclude(polygon__isnull=True)
                if _same_polygon(commune.polygon, polygon)
            ]
            commune = next(
                (item for item in matching if item.nom == name),
                matching[0] if matching else None,
            )

            if commune is None:
                Commune.objects.create(nom=name, polygon=polygon)
                created += 1
            else:
                for duplicate in matching:
                    if duplicate.pk == commune.pk:
                        continue
                    Etablissement.objects.filter(commune=duplicate).update(
                        commune=commune
                    )
                    duplicate.delete()

                commune.nom = name
                commune.polygon = polygon
                commune.save(update_fields=("nom", "polygon"))
                updated += 1

    return created, updated


def run():
    from django.core.management import call_command

    call_command("importer_communes")