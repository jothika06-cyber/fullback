from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("members", "0004_remove_complaint_address_and_coordinates"),
    ]

    operations = [
        migrations.AddField(
            model_name="complaint",
            name="address",
            field=models.CharField(default="", max_length=255),
            preserve_default=False,
        ),
    ]
