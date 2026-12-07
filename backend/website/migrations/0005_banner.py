from django.db import migrations, models

import website.models


class Migration(migrations.Migration):
    dependencies = [("website", "0004_event_image")]

    operations = [
        migrations.CreateModel(
            name="Banner",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("image", models.ImageField(upload_to="banners/", validators=[website.models.check_image_size])),
                ("focus", models.CharField(choices=[("left", "Left"), ("center", "Centre"), ("right", "Right")], default="center", help_text="Which part of the photo stays visible on phones", max_length=6)),
                ("title", models.CharField(blank=True, max_length=120)),
                ("title_kh", models.CharField(blank=True, max_length=240)),
                ("subtitle", models.CharField(blank=True, max_length=300)),
                ("subtitle_kh", models.CharField(blank=True, max_length=600)),
                ("button_text", models.CharField(blank=True, max_length=40)),
                ("button_text_kh", models.CharField(blank=True, max_length=100)),
                ("button_link", models.CharField(blank=True, help_text="A page such as /events, or a full https:// address", max_length=300)),
                ("active", models.BooleanField(default=True)),
                ("start_date", models.DateField(blank=True, null=True)),
                ("end_date", models.DateField(blank=True, null=True)),
                ("order", models.PositiveIntegerField(default=0, help_text="Smaller numbers come first")),
            ],
            options={"ordering": ["order", "id"]},
        ),
    ]
