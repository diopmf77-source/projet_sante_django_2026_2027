from django.test import TestCase
from .models import Categorie, Etablissement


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
