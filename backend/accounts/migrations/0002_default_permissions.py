from django.db import migrations

DEFAULTS = [
    ("Editor", "content"),
    ("Editor", "events"),
    ("Editor", "sponsors"),
    ("Membership officer", "events"),
    ("Membership officer", "members"),
    ("Treasurer", "payments"),
    ("Treasurer", "sponsors"),
]


def create(apps, schema_editor):
    RolePermission = apps.get_model("accounts", "RolePermission")
    for role, area in DEFAULTS:
        RolePermission.objects.get_or_create(role=role, area=area)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [migrations.RunPython(create, migrations.RunPython.noop)]
