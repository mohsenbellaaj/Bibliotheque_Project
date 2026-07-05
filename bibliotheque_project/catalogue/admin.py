from django.contrib import admin

from .models import Categorie, Livre


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom", "description")
    search_fields = ("nom",)


@admin.register(Livre)
class LivreAdmin(admin.ModelAdmin):
    list_display = ("titre", "auteur", "categorie", "date_publication", "nombre_pages", "date_ajout")
    list_filter = ("categorie", "date_publication", "date_ajout")
    search_fields = ("titre", "auteur", "resume")
    autocomplete_fields = ("categorie",)
    date_hierarchy = "date_publication"
