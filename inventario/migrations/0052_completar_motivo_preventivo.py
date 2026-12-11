from django.db import migrations


def completar_motivo_preventivo(apps, schema_editor):
    MantenimientoEquipo = apps.get_model("inventario", "MantenimientoEquipo")
    MantenimientoEquipo.objects.using(schema_editor.connection.alias).filter(
        tipo="PREVENTIVO", motivo="",
    ).update(motivo="Mantenimiento preventivo")


class Migration(migrations.Migration):
    dependencies = [("inventario", "0051_api_movil_campos_asignacion")]

    operations = [
        migrations.RunPython(completar_motivo_preventivo, migrations.RunPython.noop),
    ]
