import json
from datetime import date, timedelta

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from membership.models import Member, MembershipApplication, Payment
from website import models

SEED = settings.BASE_DIR / "seed"


class Command(BaseCommand):
    help = "Load the content shown on the website design. --samples also adds made-up people and payments."

    def add_arguments(self, parser):
        parser.add_argument("--samples", action="store_true", help="also add fake members, applications, payments, ...")

    def attach(self, obj, field, relative):
        if relative:
            with open(SEED / "images" / relative, "rb") as handle:
                getattr(obj, field).save(relative.split("/")[-1], File(handle), save=True)

    @transaction.atomic
    def handle(self, *args, samples=False, **options):
        if models.BoardMember.objects.exists() or models.Event.objects.exists():
            raise CommandError("The database already has content, so nothing was changed.")
        data = json.loads((SEED / "content.json").read_text(encoding="utf-8"))
        models.SiteSettings.load()

        years = {y: models.BoardYear.objects.get_or_create(year=y)[0] for y in data["years"]}
        for row in data["board"]:
            photo = row.pop("photo")
            obj = models.BoardMember.objects.create(**{**row, "year": years[row["year"]]})
            self.attach(obj, "photo", photo)
        for row in data["events"]:
            if row["sample"] and not samples:
                continue
            models.Event.objects.create(**row)
        for model, key, field in ((models.Project, "projects", "image"), (models.News, "news", "image"), (models.Sponsor, "sponsors", "logo")):
            for row in data[key]:
                picture = row.pop(field)
                self.attach(model.objects.create(**row), field, picture)
        if samples:
            self.add_samples()
        self.stdout.write(self.style.SUCCESS("Content loaded." + (" Sample records added." if samples else "")))

    def add_samples(self):
        jobs = ["Marketing officer", "Student", "Software developer", "Small business owner"]
        interests = ["Individual Development", "Community Impact", "Business & Entrepreneurship", "International Cooperation"]
        members = [
            Member.objects.create(
                name=f"Sample Member {i:02d}", phone=f"011 000 {i:03d}", email=f"member{i}@example.com",
                occupation=jobs[i % 4], dob=date(1990 + i % 12, 1 + i % 9, 10), joined=date(2021 + i % 6, 1 + i % 9, 1),
                status="Expired" if i % 7 == 0 else "Active",
            )
            for i in range(1, 25)
        ]
        for i in range(1, 7):
            MembershipApplication.objects.create(
                full_name=f"Sample Applicant {i:02d}", phone=f"012 000 {i:03d}", email=f"applicant{i}@example.com",
                dob=date(1996 + i % 6, i, 15), occupation=jobs[i % 4], interest=interests[i % 4],
                reason="Sample answer: I want to grow as a leader and help my community.",
                status="New" if i <= 3 else "Interview",
            )
        events = list(models.Event.objects.filter(date__gte=date.today()).order_by("date")[:3])
        for i in range(1, 13):
            if not events:
                break
            models.Registration.objects.create(
                event=events[i % len(events)], full_name=f"Sample Guest {i:02d}", phone=f"010 000 {i:03d}",
                email=f"guest{i}@example.com", organisation="Sample company", attendee_type="Guest" if i % 3 == 0 else "JCI member",
                status="Pending" if i % 2 else "Confirmed",
            )
        for i, company in enumerate("ABC", 1):
            models.SponsorEnquiry.objects.create(
                company=f"Sample Company {company}", contact_person=f"Sample Contact {company}", phone=f"015 000 00{i}",
                email=f"contact{i}@example.com", support_type=["Main Sponsor", "In-Kind Sponsor", "Project Sponsor"][i - 1],
                message="Sample message: we would like to know how to support your next event.",
                status="New" if i < 3 else "Contacted",
            )
        for i, member in enumerate(members[:14]):
            event_fee = i % 4 == 3
            Payment.objects.create(
                member=member, kind="Event fee" if event_fee else "Membership fee", amount=10 if event_fee else 40,
                method=["KHQR", "Cash", "Bank transfer"][i % 3], date=date.today() - timedelta(days=i * 3),
                status="Pending" if i in (1, 4, 8) else "Paid",
            )
