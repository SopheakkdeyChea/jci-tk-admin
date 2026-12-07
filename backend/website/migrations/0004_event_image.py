from django.db import migrations, models

import website.models


class Migration(migrations.Migration):
    dependencies = [("website", "0003_fill_content_fields")]

    operations = [
        migrations.AddField(
            model_name="event",
            name="image",
            field=models.ImageField(blank=True, upload_to="events/", validators=[website.models.check_image_size]),
        ),
    ]
