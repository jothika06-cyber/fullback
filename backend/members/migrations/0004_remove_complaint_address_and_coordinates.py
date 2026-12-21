from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("members", "0003_complaint_latitude_complaint_longitude"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="complaint",
            name="address",
        ),
        migrations.RemoveField(
            model_name="complaint",
            name="latitude",
        ),
        migrations.RemoveField(
            model_name="complaint",
            name="longitude",
        ),
    ]
