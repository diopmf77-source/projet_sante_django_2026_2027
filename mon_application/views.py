from django.shortcuts import redirect, render
from mon_application.models import Etablissement
from django.http import HttpResponse
from .forms import EtablissementForm

# Create your views here.

def etablissement_list(request):
    etablissements = Etablissement.objects.all()
    return render(request, 'etablissement_list.html', {'etablissements': etablissements})

def detail_etablissement(request, id):
    etablissement = Etablissement.objects.get(id=id)

    context = {
        'etablissement': etablissement
    }
    return render(request, 'detail_etablissement.html', context)

def home(request):
    return render(request, 'home.html')

def creer_etablissement(request):
    if request.method == 'POST':
        form = EtablissementForm(request.POST)
        if form.is_valid():
            nom = form.cleaned_data['nom']
            categorie = form.cleaned_data['categorie']
            etablissement = Etablissement(nom=nom, categorie=categorie)
            etablissement.save()
            return redirect('etablissement_list')

    else:
        form = EtablissementForm()

    context = {
        'form': form
    }
    return render(request, 'creer_etablissement.html', context)