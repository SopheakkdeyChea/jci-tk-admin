"""
For a database that was loaded with seed_demo before these fields existed:
fills them from seed/content.json. Only empty values are filled, so nothing typed in the admin is overwritten.
"""
import json

from django.conf import settings
from django.db import migrations


def fill(apps, schema_editor):
    source = settings.BASE_DIR / "seed" / "content.json"
    if not source.exists():
        return
    data = json.loads(source.read_text(encoding="utf-8"))

    def update(queryset, values):
        for row in queryset:
            changed = False
            for field, value in values.items():
                if value and not getattr(row, field):
                    setattr(row, field, value)
                    changed = True
            if changed:
                row.save()

    BoardMember = apps.get_model("website", "BoardMember")
    for item in data["board"]:
        update(BoardMember.objects.filter(year__year=item["year"], name=item["name"]),
               {"duty": item["duty"], "duty_kh": item["duty_kh"]})
    Event = apps.get_model("website", "Event")
    for item in data["events"]:
        update(Event.objects.filter(title=item["title"], date=item["date"]),
               {"link": item["link"], "sample": item["sample"], "venue_kh": item["venue_kh"]})
    Project = apps.get_model("website", "Project")
    for item in data["projects"]:
        update(Project.objects.filter(title=item["title"]),
               {"year_kh": item["year_kh"], "place_kh": item["place_kh"], "sample": item["sample"]})


def fill_more(apps, schema_editor):
    News = apps.get_model("website", "News")
    source = settings.BASE_DIR / "seed" / "content.json"
    if source.exists():
        for item in json.loads(source.read_text(encoding="utf-8"))["news"]:
            News.objects.filter(title=item["title"], source_kh="").update(source_kh=item["source_kh"])
    # Match the address printed on the website, unless it was edited in the admin.
    apps.get_model("website", "SiteSettings").objects.filter(
        address="REAL Café Kapal TK, Toul Kok 2, Corner Street 592, and St 606, Phnom Penh 12152"
    ).update(address="REAL Café Kapal TK, Toul Kok 2, Corner Street 592 and St 606, Phnom Penh 12152")
    # The first demo load put two officers in a different order from the website.
    BoardMember = apps.get_model("website", "BoardMember")
    officers = BoardMember.objects.filter(year__year=2026)
    third, fourth = officers.filter(name="Tho Phirath", order=2), officers.filter(name="Phlong Sambath", order=3)
    if third.exists() and fourth.exists():
        third.update(order=3)
        fourth.update(order=2)


class Migration(migrations.Migration):
    dependencies = [("website", "0002_website_content_fields")]
    operations = [
        migrations.RunPython(fill, migrations.RunPython.noop),
        migrations.RunPython(fill_more, migrations.RunPython.noop),
    ]
