import io
import json
from unittest.mock import patch

from django.contrib.gis.geos import Point, Polygon
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Categorie, Commune, Etablissement


class MapPageTests(SimpleTestCase):
    def test_map_page_loads_with_leaflet_container(self):
        response = self.client.get('/carte/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'carte.html')
        self.assertContains(response, 'id="Map_thies"')
        self.assertContains(response, 'css/map.js')
        self.assertContains(response, 'tile.openstreetmap.fr/osmfr')
        self.assertContains(
            response,
            f'data-communes-url="{reverse("communes_data")}"',
        )


class GeoJSONTests(TestCase):
    def test_endpoint_returns_all_located_establishments_and_skips_unlocated(self):
        Etablissement.objects.create(
            nom="Centre A",
            categorie="Centre de santé",
            geom=Point(-16.96, 14.79, srid=4326),
        )
        Etablissement.objects.create(
            nom="Poste B",
            categorie="Poste de santé",
            latitude=14.80,
            longitude=-16.95,
        )
        Etablissement.objects.create(nom="Sans coordonnées", categorie="Autre")

        response = self.client.get(reverse("geojson_data"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        payload = response.json()
        self.assertEqual(payload["type"], "FeatureCollection")
        self.assertEqual(len(payload["features"]), 2)
        self.assertEqual(
            payload["features"][0]["geometry"]["coordinates"],
            [-16.96, 14.79],
        )
        self.assertEqual(payload["features"][1]["properties"]["categorie"], "Poste de santé")
        self.assertEqual(
            payload["features"][1]["geometry"]["coordinates"],
            [-16.95, 14.8],
        )

    def test_commune_endpoint_serializes_polygon_geometry(self):
        Commune.objects.create(
            nom="Thiès Nord",
            polygon=Polygon(
                (
                    (-17.0, 14.7),
                    (-16.9, 14.7),
                    (-16.9, 14.8),
                    (-17.0, 14.8),
                    (-17.0, 14.7),
                ),
                srid=4326,
            ),
        )

        response = self.client.get(reverse("communes_data"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/geo+json")
        payload = response.json()
        self.assertEqual(payload["type"], "FeatureCollection")
        self.assertEqual(payload["features"][0]["properties"]["nom"], "Thiès Nord")
        self.assertEqual(payload["features"][0]["geometry"]["type"], "Polygon")


class CommuneImportTests(TestCase):
    def test_import_command_loads_valid_communes_without_duplicates(self):
        call_command("importer_communes", verbosity=0)
        call_command("importer_communes", verbosity=0)

        communes = list(Commune.objects.all())
        self.assertEqual(len(communes), 15)
        self.assertTrue(
            all(
                commune.polygon
                and commune.polygon.srid == 4326
                and commune.polygon.valid
                for commune in communes
            )
        )


class EstablishmentDetailsTests(TestCase):
    def test_details_display_string_category_and_geometry_coordinates(self):
        establishment = Etablissement.objects.create(
            nom="Centre de santé test",
            categorie="Centre de santé",
            geom=Point(-16.96, 14.79, srid=4326),
        )

        response = self.client.get(
            reverse("detail_etablissement", args=[establishment.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Centre de santé")
        self.assertContains(response, "14,79")
        self.assertContains(response, "-16,96")


class EstablishmentCreationTests(TestCase):
    def setUp(self):
        self.category = Categorie.objects.create(nom="Clinique")

    def test_creation_saves_category_name_and_point_geometry(self):
        response = self.client.post(
            reverse("creer_etablissement"),
            {
                "nom": "Clinique du Centre",
                "categorie": self.category.pk,
                "latitude": "14.79",
                "longitude": "-16.96",
            },
        )

        self.assertRedirects(response, reverse("etablissement_list"))
        establishment = Etablissement.objects.get(nom="Clinique du Centre")
        self.assertEqual(establishment.categorie, "Clinique")
        self.assertEqual(establishment.geom, Point(-16.96, 14.79, srid=4326))

    def test_creation_rejects_a_partial_coordinate_pair(self):
        response = self.client.post(
            reverse("creer_etablissement"),
            {
                "nom": "Clinique sans longitude",
                "categorie": self.category.pk,
                "latitude": "14.79",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Etablissement.objects.filter(nom="Clinique sans longitude").exists()
        )


class EstablishmentImportTests(TestCase):
    @patch(
        "mon_application.management.commands.importer_etablissements.urllib.request.urlopen"
    )
    def test_import_saves_category_and_geometry(self, mock_urlopen):
        mock_urlopen.return_value = io.BytesIO(
            json.dumps({
                "elements": [{
                    "type": "node",
                    "id": 1,
                    "lat": 14.79,
                    "lon": -16.96,
                    "tags": {"name": "Hôpital test", "amenity": "hospital"},
                }]
            }).encode()
        )

        call_command("importer_etablissements", verbosity=0)

        establishment = Etablissement.objects.get(nom="Hôpital test")
        self.assertEqual(establishment.categorie, "Hôpital")
        self.assertEqual(establishment.geom, Point(-16.96, 14.79, srid=4326))


class HomePageTests(TestCase):
    def test_home_page_displays_home_template(self):
        response = self.client.get('/mon_application/home/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')


class EtablissementListUrlTests(TestCase):
    def test_singular_url_displays_establishment_list(self):
        response = self.client.get('/mon_application/etablissement/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'etablissement_list.html')


class CreerEtablissementTests(TestCase):
    def test_create_page_displays_form(self):
        response = self.client.get('/mon_application/creer_etablissement/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'creer_etablissement.html')

    def test_valid_submission_creates_establishment(self):
        categorie = Categorie.objects.create(nom='Clinique')

        response = self.client.post(
            '/mon_application/creer_etablissement/',
            {'nom': 'Clinique du Centre', 'categorie': categorie.pk},
        )

        self.assertRedirects(response, '/mon_application/etablissements/')
        self.assertTrue(
            Etablissement.objects.filter(
                nom='Clinique du Centre',
                categorie=categorie,
            ).exists()
        )

    def test_plural_url_remains_available(self):
        response = self.client.get('/mon_application/etablissements/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'etablissement_list.html')
