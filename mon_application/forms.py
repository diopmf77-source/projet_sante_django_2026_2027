from django import forms
from .models import Etablissement, Categorie


class EtablissementForm(forms.Form):
    nom = forms.CharField(max_length=200, label="Nom", widget=forms.TextInput(attrs={'class': 'form-control'}))
    categorie = forms.ModelChoiceField(queryset=Categorie.objects.all(), label="Catégorie", widget=forms.Select(attrs={'class': 'form-control'}))

class EtablissementModelForm(forms.ModelForm):
    class Meta:
        model = Etablissement
        fields = ['nom', 'categorie', 'commune', 'latitude', 'longitude']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'categorie': forms.Select(attrs={'class': 'form-control'}),
            'commune': forms.Select(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
        }   