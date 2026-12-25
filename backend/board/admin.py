from django.apps import apps
from django.contrib import admin
from django.db import models

admin.site.site_header = "Atmabodha — управление"
admin.site.site_title = "Atmabodha"
admin.site.index_title = "Разделы, треды и посты"

app = apps.get_app_config("board")

for model in app.get_models():
    if admin.site.is_registered(model):
        continue

    list_display = [
        f.name for f in model._meta.fields
        if not isinstance(f, models.TextField)
    ]
    search_fields = [
        f.name for f in model._meta.fields
        if isinstance(f, (models.CharField, models.TextField))
    ]

    admin_cls = type(
        f"{model.__name__}Admin",
        (admin.ModelAdmin,),
        {
            "list_display": list_display or ("__str__",),
            "search_fields": search_fields,
        },
    )
    admin.site.register(model, admin_cls)
