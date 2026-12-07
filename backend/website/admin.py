from django.contrib import admin

from . import models

for model in (models.BoardYear, models.BoardMember, models.PresidentMessage, models.Event, models.Registration,
              models.Project, models.News, models.Banner, models.Sponsor, models.SponsorEnquiry, models.SiteSettings):
    admin.site.register(model)
