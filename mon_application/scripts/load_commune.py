from mon_application.models import Commune
from django.contrib.gis.utils import LayerMapping
from pathlib import Path



Layer_Mapping = {
    "nom":"NOM_COMM",
    "polygon":"POLYGON"


}

commune_shp =Path(__file__).parent / 'data' / 'Com_dept_Thies' / 'Limites_communes_thies.shp'
def run():

   print('Chargement des etablissement de sante...')
   LayerMapping(Commune, commune_shp, Layer_Mapping, transform=True).save(strict=False,)