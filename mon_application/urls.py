from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("home/", views.home, name="home"),
    path("carte/", views.carte, name="carte"),
    path("etablissements/", views.etablissement_list, name="etablissement_list"),
    path("etablissement/", views.etablissement_list, name="etablissement_list_singular"),
    path(
        "detail_etablissement/<int:id>/",
        views.detail_etablissement,
        name="detail_etablissement",
    ),
    path("creer_etablissement/", views.creer_etablissement, name="creer_etablissement"),
    path("geojson_data/", views.geojson_data, name="geojson_data"),
    path("communes_data/", views.communes_data, name="communes_data"),
]