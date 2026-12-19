from django.contrib.gis.geos import Point
from django.core.serializers import serialize
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import EtablissementForm
from .models import Commune, Etablissement


def etablissement_list(request):
    etablissements = Etablissement.objects.all().order_by("pk")
    return render(request, 'etablissement_list.html', {'etablissements': etablissements})

def detail_etablissement(request, id):
    etablissement = get_object_or_404(Etablissement, id=id)
    return render(request, "detail_etablissement.html", {"etablissement": etablissement})

def home(request):
    return render(request, 'home.html')

def carte(request):
    return render(request, 'carte.html')

def creer_etablissement(request):
    if request.method == 'POST':
        form = EtablissementForm(request.POST)
        if form.is_valid():
            latitude = form.cleaned_data["latitude"]
            longitude = form.cleaned_data["longitude"]
            geom = (
                Point(longitude, latitude, srid=4326)
                if latitude is not None
                else None
            )
            Etablissement.objects.create(
                nom=form.cleaned_data["nom"],
                categorie=form.cleaned_data["categorie"].nom,
                latitude=latitude,
                longitude=longitude,
                geom=geom,
            )
            return redirect('etablissement_list')

    else:
        form = EtablissementForm()

    context = {
        'form': form
    }
    return render(request, 'creer_etablissement.html', context)

def geojson_data(request):
    features = []
    etablissements = Etablissement.objects.all().order_by("pk")
    for etablissement in etablissements:
        point = etablissement.geom
        if point is None:
            if etablissement.latitude is None or etablissement.longitude is None:
                continue
            point = Point(etablissement.longitude, etablissement.latitude, srid=4326)
        elif point.srid != 4326:
            point = point.transform(4326, clone=True)

        features.append({
            "type": "Feature",
            "properties": {
                "id": etablissement.pk,
                "nom": etablissement.nom,
                "categorie": etablissement.categorie,
            },
            "geometry": {
                "type": "Point",
                "coordinates": [point.x, point.y],
            },
        })

    return JsonResponse(
        {"type": "FeatureCollection", "features": features},
        json_dumps_params={"ensure_ascii": False},
    )
def communes_data(request):
    data = serialize(
        "geojson",
        Commune.objects.filter(polygon__isnull=False).order_by("pk"),
        geometry_field="polygon",
        fields=("nom",),
    )
    return HttpResponse(data, content_type="application/geo+json")