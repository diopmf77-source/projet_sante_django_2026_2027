from django.contrib import admin

from mon_application.models import Categorie, Commune, Etablissement

# Register your models here.

admin.site.register(Categorie)
admin.site.register(Commune)
admin.site.register(Etablissement)