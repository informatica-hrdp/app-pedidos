"""Crea los grupos de rol que usa el sistema."""

from django.db import migrations

GRUPOS = ("Administrador", "Compras", "Servicio")


def crear_grupos(apps, schema_editor):
    Grupo = apps.get_model("auth", "Group")
    for nombre in GRUPOS:
        Grupo.objects.get_or_create(name=nombre)


def borrar_grupos(apps, schema_editor):
    Grupo = apps.get_model("auth", "Group")
    Grupo.objects.filter(name__in=GRUPOS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("cuentas", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(crear_grupos, borrar_grupos),
    ]
