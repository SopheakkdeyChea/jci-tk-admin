from django.contrib import admin

from .models import Member, MembershipApplication, Payment

admin.site.register(Member)
admin.site.register(MembershipApplication)
admin.site.register(Payment)
