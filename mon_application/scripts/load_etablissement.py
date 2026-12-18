from mon_application.models import Etablissement
from django.contrib.gis.utils import LayerMapping
from pathlib import Path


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