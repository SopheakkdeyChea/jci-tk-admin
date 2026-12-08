from django.db import migrations, models

import website.models


def fill_codes(apps, schema_editor):
    Registration = apps.get_model("website", "Registration")
    used = set()
    for row in Registration.objects.filter(code__isnull=True):
        code = website.models.make_registration_code()
        while code in used:
            code = website.models.make_registration_code()
        used.add(code)
        row.code = code
        row.save(update_fields=["code"])


class Migration(migrations.Migration):

    dependencies = [
        ("website", "0020_youtube_links"),
    ]

    operations = [
        migrations.AddField(
            model_name="registration",
            name="code",
            field=models.CharField(editable=False, max_length=16, null=True),
        ),
        migrations.RunPython(fill_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="registration",
            name="code",
            field=models.CharField(
                default=website.models.make_registration_code, editable=False, max_length=16, unique=True
            ),
        ),
    ]
