from django.db import migrations


def clear_old_detection_results(apps, schema_editor):
    detection = apps.get_model("detector", "Detection")
    detection.objects.using(schema_editor.connection.alias).all().delete()


class Migration(migrations.Migration):
    dependencies = [("detector", "0003_detection_detections")]

    operations = [migrations.RunPython(clear_old_detection_results)]
