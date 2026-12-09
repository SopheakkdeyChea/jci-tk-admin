import re
import secrets

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

MAX_IMAGE_MB = 5


def check_image_size(file):
    if file.size > MAX_IMAGE_MB * 1024 * 1024:
        raise ValidationError(f"The image must be smaller than {MAX_IMAGE_MB} MB.")


def image_field(folder):
    return models.ImageField(upload_to=folder, blank=True, validators=[check_image_size])


YOUTUBE_ADDRESS = re.compile(r"^https?://((www|m|music)\.)?(youtube\.com|youtube-nocookie\.com)/(watch\?|embed/|shorts/|live/)\S+$|^https?://youtu\.be/\S+$")


def check_youtube(value):
    if value and not YOUTUBE_ADDRESS.match(value):
        raise ValidationError("Paste a YouTube link, for example https://www.youtube.com/watch?v=...")


def youtube_field():
    return models.URLField(blank=True, max_length=300, validators=[check_youtube], help_text="A YouTube link. The video is shown on the page")


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BoardYear(models.Model):
    year = models.PositiveIntegerField(unique=True)

    class Meta:
        ordering = ["-year"]

    def __str__(self):
        return str(self.year)


class BoardGroup(models.TextChoices):
    OFFICERS = "Executive officers"
    VICE_PRESIDENTS = "Vice Presidents"
    ADVISORS = "Advisors and committee"
    DIRECTORS = "Directors"


class BoardMember(Timestamped):
    year = models.ForeignKey(BoardYear, on_delete=models.CASCADE, related_name="members")
    name = models.CharField(max_length=120)
    name_kh = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=120)
    role_kh = models.CharField(max_length=160, blank=True)
    group = models.CharField(max_length=40, choices=BoardGroup.choices, default=BoardGroup.DIRECTORS)
    photo = image_field("board/")
    duty = models.TextField(blank=True, help_text="About this role")
    duty_kh = models.TextField(blank=True)
    occupation = models.CharField(max_length=160, blank=True, help_text="Occupation / company")
    occupation_kh = models.CharField(max_length=200, blank=True)
    member_since = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Year they joined JCI")
    contact = models.CharField(max_length=160, blank=True, help_text="Shown publicly: phone, email or Telegram")
    bio = models.TextField(blank=True, help_text="Biography")
    bio_kh = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.name} ({self.year})"


class PublishStatus(models.TextChoices):
    DRAFT = "Draft"
    PUBLISHED = "Published"


class PresidentMessage(Timestamped):
    year = models.OneToOneField(BoardYear, on_delete=models.CASCADE, related_name="message")
    president = models.ForeignKey(BoardMember, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    head_en = models.CharField(max_length=200, blank=True)
    body_en = models.TextField(blank=True)
    head_kh = models.CharField(max_length=300, blank=True)
    body_kh = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=PublishStatus.choices, default=PublishStatus.DRAFT)


class Category(models.TextChoices):
    TRAINING = "Training"
    MEMBERS = "Members"
    COMMUNITY = "Community"
    BUSINESS = "Business"
    INTERNATIONAL = "International"


class Event(Timestamped):
    title = models.CharField(max_length=200)
    title_kh = models.CharField(max_length=300, blank=True)
    date = models.DateField()
    time = models.TimeField(null=True, blank=True)
    venue = models.CharField(max_length=200, blank=True)
    venue_kh = models.CharField(max_length=300, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.TRAINING)
    description = models.TextField(blank=True, max_length=2000, help_text="What the event is about, shown on the Events and Register pages")
    description_kh = models.TextField(blank=True, max_length=3000)
    capacity = models.PositiveIntegerField(default=30)
    ticket_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
                                       help_text="USD per person. Empty or 0 means a free event")
    member_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
                                       help_text="USD for JCI members. Empty means the normal ticket price")
    student_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
                                        help_text="USD for students. Empty means the normal ticket price")
    link = models.URLField(blank=True, max_length=500, help_text="News report, shown on past events")
    map_url = models.URLField(blank=True, max_length=500, help_text="Google Maps link. When empty, the website searches for the venue name")
    video_url = youtube_field()
    image = image_field("events/")
    sample = models.BooleanField(default=False, help_text="Shows a Sample label on the website")
    status = models.CharField(max_length=10, choices=PublishStatus.choices, default=PublishStatus.DRAFT)

    class Meta:
        ordering = ["date", "id"]

    def __str__(self):
        return f"{self.title} ({self.date})"

    def seats_taken(self):
        return self.registrations.exclude(status=RegistrationStatus.CANCELLED).count()

    @property
    def price(self):
        """The ticket price when the event is paid, otherwise None."""
        return self.ticket_price if self.ticket_price and self.ticket_price > 0 else None

    def price_for(self, attendee_type):
        """What this person pays: JCI members and students may have their own price, everyone else pays the ticket price.
        An empty discount field means no discount; 0 means free for that group. None means free."""
        own = {"JCI member": self.member_price, "Student": self.student_price}.get(attendee_type)
        value = own if own is not None else self.ticket_price
        return value if value and value > 0 else None

    @property
    def is_paid(self):
        return any(v and v > 0 for v in (self.ticket_price, self.member_price, self.student_price))


class EventPhoto(models.Model):
    """A picture in an event's album, shown on the website's Gallery."""

    MAX_PER_EVENT = 40

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="event-photos/", validators=[check_image_size])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.event} photo {self.pk}"


class RegistrationStatus(models.TextChoices):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    ATTENDED = "Attended"
    CANCELLED = "Cancelled"


class PaymentStatus(models.TextChoices):
    FREE = "Free"
    AWAITING = "Awaiting payment"
    PAID = "Paid"


CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0, O, 1, I or L: easy to read out at the door


def make_registration_code():
    """A reference such as JCI-7KQ9X2MA, not in use by another registration."""
    while True:
        code = "JCI-" + "".join(secrets.choice(CODE_LETTERS) for _ in range(8))
        if not Registration.objects.filter(code=code).exists():
            return code


class Registration(Timestamped):
    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="registrations")
    code = models.CharField(max_length=16, unique=True, default=make_registration_code, editable=False)
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=40)
    email = models.EmailField()
    organisation = models.CharField(max_length=160, blank=True)
    attendee_type = models.CharField(max_length=40, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=RegistrationStatus.choices, default=RegistrationStatus.PENDING)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.FREE)
    amount = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="The ticket price when this person registered")
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class ProjectStatus(models.TextChoices):
    PLANNED = "Planned"
    ONGOING = "Ongoing"
    COMPLETED = "Completed"
    NOT_SET = "Not set"


class Project(Timestamped):
    title = models.CharField(max_length=200)
    title_kh = models.CharField(max_length=300, blank=True)
    area = models.CharField(max_length=60, default="Community Impact")
    status = models.CharField(max_length=10, choices=ProjectStatus.choices, default=ProjectStatus.PLANNED)
    year = models.CharField(max_length=40, blank=True, help_text="Year or date as shown on the website")
    place = models.CharField(max_length=200, blank=True)
    year_kh = models.CharField(max_length=80, blank=True)
    place_kh = models.CharField(max_length=300, blank=True)
    sample = models.BooleanField(default=False)
    short = models.CharField(max_length=300, blank=True)
    short_kh = models.CharField(max_length=500, blank=True)
    body = models.TextField(blank=True)
    body_kh = models.TextField(blank=True)
    link = models.URLField(blank=True, max_length=500)
    video_url = youtube_field()
    image = image_field("projects/")

    class Meta:
        ordering = ["id"]


class News(Timestamped):
    title = models.CharField(max_length=250)
    title_kh = models.CharField(max_length=400, blank=True)
    date = models.DateField()
    excerpt = models.CharField(max_length=500, blank=True)
    excerpt_kh = models.CharField(max_length=800, blank=True)
    body = models.TextField(blank=True)
    body_kh = models.TextField(blank=True)
    source = models.CharField(max_length=120, blank=True)
    source_kh = models.CharField(max_length=200, blank=True)
    link = models.URLField(blank=True, max_length=500)
    video_url = youtube_field()
    image = image_field("news/")
    status = models.CharField(max_length=10, choices=PublishStatus.choices, default=PublishStatus.DRAFT)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name_plural = "news"


class Banner(Timestamped):
    """A slide of the home page banner. With no live banners the website shows its built-in team photo."""

    FOCUS = [("left", "Left"), ("center", "Centre"), ("right", "Right")]
    STYLES = [("photo", "Full photo"), ("spotlight", "Spotlight (blue banner with a portrait)"), ("rings", "Rings (blue banner with rings and a photo on the left)")]

    style = models.CharField(max_length=10, choices=STYLES, default="photo")
    image = models.ImageField(upload_to="banners/", validators=[check_image_size])
    image2 = models.ImageField(upload_to="banners/", blank=True, validators=[check_image_size], help_text="Spotlight only: second portrait")
    image3 = models.ImageField(upload_to="banners/", blank=True, validators=[check_image_size], help_text="Spotlight only: third portrait")
    focus = models.CharField(max_length=6, choices=FOCUS, default="center", help_text="Which part of the photo stays visible on phones")
    title = models.CharField(max_length=120, blank=True)
    title_kh = models.CharField(max_length=240, blank=True)
    subtitle = models.CharField(max_length=300, blank=True)
    subtitle_kh = models.CharField(max_length=600, blank=True)
    button_text = models.CharField(max_length=40, blank=True)
    button_text_kh = models.CharField(max_length=100, blank=True)
    button_link = models.CharField(max_length=300, blank=True, help_text="A page such as /events, or a full https:// address")
    active = models.BooleanField(default=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0, help_text="Smaller numbers come first")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title or f"Banner {self.pk}"

    def state(self, today=None):
        today = today or timezone.localdate()
        if not self.active:
            return "Hidden"
        if self.start_date and self.start_date > today:
            return "Scheduled"
        if self.end_date and self.end_date < today:
            return "Ended"
        return "Live"


class SponsorTier(models.TextChoices):
    NATIONAL = "National Partner"
    MAIN = "Main Sponsor"
    IN_KIND = "In-Kind Sponsor"
    PROJECT = "Project Sponsor"


class Sponsor(Timestamped):
    name = models.CharField(max_length=160)
    tier = models.CharField(max_length=30, choices=SponsorTier.choices, default=SponsorTier.IN_KIND)
    logo = image_field("sponsors/")
    shown = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]


class MemberStory(Timestamped):
    """A short quote from a member, shown on the home page."""
    name = models.CharField(max_length=120)
    name_kh = models.CharField(max_length=120, blank=True)
    detail = models.CharField(max_length=120, blank=True, help_text="For example: Member since 2024 · Business")
    detail_kh = models.CharField(max_length=120, blank=True)
    quote = models.TextField(max_length=400)
    quote_kh = models.TextField(max_length=400, blank=True)
    photo = image_field("stories/")
    shown = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "member stories"


class EnquiryStatus(models.TextChoices):
    NEW = "New"
    CONTACTED = "Contacted"
    APPROVED = "Approved"
    DECLINED = "Declined"


class SponsorEnquiry(Timestamped):
    company = models.CharField(max_length=160)
    contact_person = models.CharField(max_length=120)
    position = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=40)
    email = models.EmailField()
    support_type = models.CharField(max_length=60, blank=True)
    message = models.TextField(blank=True)
    logo = image_field("sponsor-enquiries/")  # sent with the form; moves to the sponsor when the enquiry is approved
    status = models.CharField(max_length=10, choices=EnquiryStatus.choices, default=EnquiryStatus.NEW)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "sponsor enquiries"


class MessageStatus(models.TextChoices):
    NEW = "New"
    REPLIED = "Replied"


class ContactMessage(Timestamped):
    """A message sent from the Contact page."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    message = models.TextField(max_length=3000)
    status = models.CharField(max_length=10, choices=MessageStatus.choices, default=MessageStatus.NEW)

    class Meta:
        ordering = ["-created_at", "-id"]


class SiteSettings(models.Model):
    """One row only."""

    email = models.EmailField(default="jci.toulkork@gmail.com")
    phone = models.CharField(max_length=40, default="+855 61 797 978")
    address = models.TextField(default="REAL Café Kapal TK, Toul Kok 2, Corner Street 592 and St 606, Phnom Penh 12152", blank=True)
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    tiktok = models.URLField(blank=True)
    telegram = models.URLField(blank=True)
    stat_members = models.PositiveIntegerField(default=80)
    stat_projects = models.PositiveIntegerField(default=20)
    stat_events = models.PositiveIntegerField(default=50)
    stat_partners = models.PositiveIntegerField(default=10)
    default_language = models.CharField(max_length=10, choices=[("English", "English"), ("Khmer", "Khmer")], default="English")
    membership_fee = models.DecimalField(max_digits=8, decimal_places=2, default=40)
    student_discount_percent = models.PositiveSmallIntegerField(default=50, validators=[MaxValueValidator(100)], help_text="Taken off the yearly fee when the applicant is a student")
    show_visitors = models.BooleanField(default=False, help_text="Show the flags of the countries that visited, in the website footer")

    class Meta:
        verbose_name_plural = "site settings"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class AboutPage(models.Model):
    """One row only. A blank field means the website keeps its built-in wording."""

    intro = models.TextField(blank=True)
    intro_kh = models.TextField(blank=True)
    team_photo = models.ImageField(upload_to="about/", blank=True, validators=[check_image_size])
    vision = models.TextField(blank=True)
    vision_kh = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    mission_kh = models.TextField(blank=True)
    item1_title = models.CharField(max_length=80, blank=True)
    item1_title_kh = models.CharField(max_length=160, blank=True)
    item1_text = models.CharField(max_length=300, blank=True)
    item1_text_kh = models.CharField(max_length=600, blank=True)
    item2_title = models.CharField(max_length=80, blank=True)
    item2_title_kh = models.CharField(max_length=160, blank=True)
    item2_text = models.CharField(max_length=300, blank=True)
    item2_text_kh = models.CharField(max_length=600, blank=True)
    item3_title = models.CharField(max_length=80, blank=True)
    item3_title_kh = models.CharField(max_length=160, blank=True)
    item3_text = models.CharField(max_length=300, blank=True)
    item3_text_kh = models.CharField(max_length=600, blank=True)
    item4_title = models.CharField(max_length=80, blank=True)
    item4_title_kh = models.CharField(max_length=160, blank=True)
    item4_text = models.CharField(max_length=300, blank=True)
    item4_text_kh = models.CharField(max_length=600, blank=True)
    video_url = youtube_field()

    class Meta:
        verbose_name_plural = "about page"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class AboutMilestone(Timestamped):
    """One line of "Our journey" on the About page."""

    label = models.CharField(max_length=40, help_text="A year or date, such as 2026")
    label_kh = models.CharField(max_length=80, blank=True)
    text = models.CharField(max_length=300)
    text_kh = models.CharField(max_length=600, blank=True)
    order = models.PositiveIntegerField(default=0, help_text="Smaller numbers come first")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.label}: {self.text}"


class VisitDay(models.Model):
    """How many visits came from one country on one day. No IP addresses or other personal data are kept."""

    UNKNOWN = "ZZ"

    date = models.DateField(db_index=True)
    country = models.CharField(max_length=2, help_text="Two-letter country code, or ZZ when unknown")
    count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date", "country"]
        constraints = [models.UniqueConstraint(fields=["date", "country"], name="one_row_per_country_per_day")]

    def __str__(self):
        return f"{self.date} {self.country}: {self.count}"


class VisitStat(models.Model):
    """One counter per day, kind and label, for example (2026-12-08, device, phone) = 12. Anonymous: see visitstats.py."""

    class Kind(models.TextChoices):
        CITY = "city"
        REGION = "region"
        CONTINENT = "continent"
        TIMEZONE = "timezone"
        NETWORK = "network"
        DEVICE = "device"
        BROWSER = "browser"
        SYSTEM = "system"
        LANGUAGE = "language"
        SCREEN = "screen"
        SOURCE = "source"
        VISITOR = "visitor"
        PAGE = "page"
        CLICK = "click"
        TIME = "time"

    date = models.DateField(db_index=True)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    label = models.CharField(max_length=100)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date", "kind", "label"]
        constraints = [models.UniqueConstraint(fields=["date", "kind", "label"], name="one_row_per_stat_per_day")]

    def __str__(self):
        return f"{self.date} {self.kind} {self.label}: {self.count}"
