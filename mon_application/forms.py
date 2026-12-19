from django import forms

from .models import Categorie


class EtablissementForm(forms.Form):
    nom = forms.CharField(
        max_length=100,
        label="Nom",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    categorie = forms.ModelChoiceField(
        queryset=Categorie.objects.all(),
        label="Catégorie",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    latitude = forms.FloatField(
        required=False,
        min_value=-90,
        max_value=90,
        label="Latitude",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )
    longitude = forms.FloatField(
        required=False,
        min_value=-180,
        max_value=180,
        label="Longitude",
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "any"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        latitude = cleaned_data.get("latitude")
        longitude = cleaned_data.get("longitude")
        if (latitude is None) != (longitude is None):
            raise forms.ValidationError(
                "La latitude et la longitude doivent être renseignées ensemble."
            )
        return cleaned_data