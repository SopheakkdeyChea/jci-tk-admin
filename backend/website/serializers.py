from rest_framework import serializers

from . import models


class BoardYearSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = models.BoardYear
        fields = ["id", "year", "member_count"]


class BoardMemberSerializer(serializers.ModelSerializer):
    year = serializers.SlugRelatedField(slug_field="year", queryset=models.BoardYear.objects.all())

    class Meta:
        model = models.BoardMember
        fields = ["id", "year", "name", "name_kh", "role", "role_kh", "group", "photo", "order", "duty", "duty_kh"]


class PresidentMessageSerializer(serializers.ModelSerializer):
    year = serializers.IntegerField(source="year.year", read_only=True)

    class Meta:
        model = models.PresidentMessage
        fields = ["year", "president", "head_en", "body_en", "head_kh", "body_kh", "status"]
        read_only_fields = ["status"]


class EventSerializer(serializers.ModelSerializer):
    registered = serializers.IntegerField(read_only=True, default=0)
    time = serializers.TimeField(format="%H:%M", required=False, allow_null=True)

    class Meta:
        model = models.Event
        fields = ["id", "title", "title_kh", "date", "time", "venue", "venue_kh", "category", "capacity", "status", "registered", "link", "image", "sample"]


class RegistrationSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)

    class Meta:
        model = models.Registration
        fields = ["id", "event", "event_title", "full_name", "phone", "email", "organisation", "attendee_type", "notes", "status", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Project
        exclude = ["created_at", "updated_at"]


class NewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.News
        exclude = ["created_at", "updated_at"]


class SponsorSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Sponsor
        fields = ["id", "name", "tier", "logo", "shown"]


class SponsorEnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.SponsorEnquiry
        fields = ["id", "company", "contact_person", "position", "phone", "email", "support_type", "message", "status", "created_at"]


class SiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.SiteSettings
        exclude = ["id"]
