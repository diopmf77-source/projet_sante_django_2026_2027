from pathlib import Path

from django.contrib.gis.utils import LayerMapping

from mon_application.models import Etablissement

Layer_Mapping = {
    "nom": "DESIGNATIO",
    "categorie": "DESCRIPTIF",
    "geom": "POINT",
}

sante_shp = Path(__file__).parent / 'data' / 'Sante_thies' / 'sante_thies.shp'


def run():
    print('chargement des etablissements de sante..')
    LayerMapping(
        Etablissement, sante_shp, Layer_Mapping,
        transform=True, encoding='utf-8',
    ).save(strict=False)