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
        fields = ["id", "year", "name", "name_kh", "role", "role_kh", "group", "photo", "order", "duty", "duty_kh",
                  "occupation", "occupation_kh", "member_since", "contact", "bio", "bio_kh"]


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
        fields = ["id", "title", "title_kh", "date", "time", "venue", "venue_kh", "category", "description", "description_kh", "capacity", "ticket_price", "member_price", "student_price", "status", "registered", "link", "map_url", "video_url", "image", "sample"]
        extra_kwargs = {"image": {"allow_null": True}}


class EventPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.EventPhoto
        fields = ["id", "event", "image"]

    def validate(self, data):
        event = data.get("event")
        if event and event.photos.count() >= models.EventPhoto.MAX_PER_EVENT:
            raise serializers.ValidationError({"detail": f"An album can hold {models.EventPhoto.MAX_PER_EVENT} photos. Delete one first."})
        return data


class RegistrationSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)

    class Meta:
        model = models.Registration
        fields = ["id", "code", "event", "event_title", "full_name", "phone", "email", "organisation", "attendee_type", "notes", "status", "payment_status", "amount", "paid_at", "created_at"]
        read_only_fields = ["code", "payment_status", "amount", "paid_at"]  # changed only by the Mark paid / Undo actions


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Project
        exclude = ["created_at", "updated_at"]


class NewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.News
        exclude = ["created_at", "updated_at"]


class BannerSerializer(serializers.ModelSerializer):
    state = serializers.SerializerMethodField()

    class Meta:
        model = models.Banner
        exclude = ["created_at", "updated_at"]
        extra_kwargs = {"image2": {"allow_null": True}, "image3": {"allow_null": True}}

    def get_state(self, obj):
        return obj.state()

    def validate_button_link(self, value):
        value = value.strip()
        if value and not (value.startswith("/") or value.startswith("https://") or value.startswith("http://")):
            raise serializers.ValidationError("Use a page such as /events, or a full address starting with https://")
        return value

    def validate(self, data):
        start, end = data.get("start_date"), data.get("end_date")
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "The end date is before the start date."})
        if data.get("button_text") and not (data.get("button_link") or (self.instance and self.instance.button_link)):
            raise serializers.ValidationError({"button_link": "Add a link for the button."})
        return data


class SponsorSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Sponsor
        fields = ["id", "name", "tier", "logo", "shown"]


class MemberStorySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.MemberStory
        fields = ["id", "name", "name_kh", "detail", "detail_kh", "quote", "quote_kh", "photo", "shown"]


class SponsorEnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.SponsorEnquiry
        fields = ["id", "company", "contact_person", "position", "phone", "email", "support_type", "message", "logo", "status", "created_at"]


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.ContactMessage
        fields = ["id", "name", "email", "phone", "message", "status", "created_at"]
        read_only_fields = ["name", "email", "phone", "message", "created_at"]


class SiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.SiteSettings
        exclude = ["id"]


class AboutPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.AboutPage
        exclude = ["id"]
        extra_kwargs = {"team_photo": {"allow_null": True}}


class AboutMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.AboutMilestone
        exclude = ["created_at", "updated_at"]
