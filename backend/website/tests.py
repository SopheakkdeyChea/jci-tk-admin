from datetime import timedelta
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from membership.models import Member, MembershipApplication, Payment
from website import models


def picture(kind="PNG"):
    import io
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, kind)
    return buffer.getvalue()


def sponsor_body(**extra):
    """What the public sponsor form sends: text fields and a logo picture."""
    body = {"company_or_organisation": "Acme", "contact_person": "B", "position": "", "phone_number": "012", "email": "b@x.com",
            "type_of_support": "Main Sponsor", "message": "", "consent": "on",
            "logo": SimpleUploadedFile("logo.png", picture(), content_type="image/png"), **extra}
    return {key: value for key, value in body.items() if value is not None}


def media():
    """Saves uploaded pictures in a throw-away folder."""
    import tempfile
    return override_settings(MEDIA_ROOT=tempfile.mkdtemp())


class Base(APITestCase):
    def setUp(self):
        cache.clear()  # throttle counters
        self.admin = User.objects.create_superuser("admin@test.com", "Str0ng-pass!23", name="Admin")

    def user(self, role):
        return User.objects.create_user(f"{role.split()[0].lower()}@test.com", "Str0ng-pass!23", name=role, role=role, status="Active")

    def event(self, **extra):
        data = {"title": "Workshop", "date": timezone.localdate() + timedelta(days=7), "status": "Published", "capacity": 2}
        return models.Event.objects.create(**{**data, **extra})


class AuthTests(Base):
    def test_login_and_me(self):
        response = self.client.post("/api/auth/login/", {"email": "ADMIN@test.com", "password": "Str0ng-pass!23"})
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["role"], "Administrator")

    def test_admin_api_needs_login(self):
        for path in ("dashboard", "events", "members", "users", "payments", "settings"):
            self.assertEqual(self.client.get(f"/api/admin/{path}/").status_code, 401, path)

    def test_inactive_user_cannot_log_in(self):
        user = self.user("Editor")
        user.status = "Inactive"
        user.save()
        response = self.client.post("/api/auth/login/", {"email": user.email, "password": "Str0ng-pass!23"})
        self.assertEqual(response.status_code, 401)

    def test_invite_and_set_password(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/admin/users/", {"name": "New", "email": "new@test.com", "role": "Editor"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        uid, token = response.data["invite_url"].split("/")[-2:]
        self.client.force_authenticate(None)
        weak = self.client.post("/api/auth/set-password/", {"uid": uid, "token": token, "password": "123"})
        self.assertEqual(weak.status_code, 400)
        good = {"uid": uid, "token": token, "password": "An0ther-good-one!"}
        self.assertEqual(self.client.post("/api/auth/set-password/", good).status_code, 200)
        self.assertEqual(User.objects.get(email="new@test.com").status, "Active")
        self.assertEqual(self.client.post("/api/auth/set-password/", good).status_code, 400)  # one use only


class RoleTests(Base):
    def test_roles_only_reach_their_areas(self):
        expected = {
            "Editor": {"events": 200, "projects": 200, "sponsors": 200, "members": 403, "payments": 403, "users": 403, "settings": 403},
            "Treasurer": {"payments": 200, "sponsors": 200, "events": 403, "members": 403},
            "Membership officer": {"members": 200, "applications": 200, "registrations": 200, "payments": 403, "projects": 403},
        }
        for role, paths in expected.items():
            self.client.force_authenticate(self.user(role))
            for path, code in paths.items():
                self.assertEqual(self.client.get(f"/api/admin/{path}/").status_code, code, f"{role} {path}")

    def test_changing_permissions(self):
        editor = self.user("Editor")
        self.client.force_authenticate(self.admin)
        self.client.patch("/api/admin/role-permissions/", {"role": "Editor", "area": "payments", "allowed": True}, format="json")
        self.client.force_authenticate(editor)
        self.assertEqual(self.client.get("/api/admin/payments/").status_code, 200)

    def test_last_administrator_is_protected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(f"/api/admin/users/{self.admin.id}/", {"role": "Editor"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.delete(f"/api/admin/users/{self.admin.id}/").status_code, 400)

    def test_dashboard_hides_other_areas(self):
        self.client.force_authenticate(self.user("Treasurer"))
        data = self.client.get("/api/admin/dashboard/").data
        self.assertIsNone(data["applications"])
        self.assertEqual({s["key"] for s in data["stats"]}, {"fees", "enquiries"})


class PublicFormTests(Base):
    def registration(self, **extra):
        data = {"event": "0", "event_title": "Workshop", "full_name": "A Person", "phone_number": "012", "email": "a@x.com",
                "company_or_school": "", "you_are": "Guest", "notes_or_special": "", "consent": "on"}
        return self.client.post("/api/event-registrations/", {**data, **extra}, format="json")

    def test_registration_capacity_and_duplicates(self):
        event = self.event()
        self.assertEqual(self.registration().status_code, 201)
        again = self.registration()  # same email: refused, no second row
        self.assertEqual(again.status_code, 400)
        self.assertIn("already registered", again.json()["email"][0])
        self.assertEqual(event.registrations.count(), 1)
        self.assertEqual(self.registration(email="b@x.com").status_code, 201)
        self.assertEqual(self.registration(email="c@x.com").status_code, 400)  # full

    def test_registration_rejects_draft_past_and_missing_consent(self):
        self.event(status="Draft")
        self.event(title="Old", date=timezone.localdate() - timedelta(days=1))
        self.assertEqual(self.registration().status_code, 400)
        self.assertEqual(self.registration(event_title="Old").status_code, 400)
        self.event()
        self.assertEqual(self.registration(consent="").status_code, 400)

    def test_membership_application_then_approve(self):
        body = {"full_name": "New Person", "name_in_khmer": "", "date_of_birth": "2000-01-01", "phone_number": "012",
                "email": "n@x.com", "occupation_company": "", "area_that_interests": "Community Impact", "why_do_you": "", "consent": "on"}
        self.assertEqual(self.client.post("/api/membership-applications/", body, format="json").status_code, 201)
        application = MembershipApplication.objects.get()
        self.client.force_authenticate(self.admin)
        for _ in range(2):  # approving twice must not create two members
            self.assertEqual(self.client.post(f"/api/admin/applications/{application.id}/approve/").status_code, 200)
        self.assertEqual(Member.objects.count(), 1)
        self.assertEqual(self.client.post(f"/api/admin/applications/{application.id}/reject/").status_code, 400)

    def test_sponsor_enquiry_then_convert(self):
        with media():
            self.assertEqual(self.client.post("/api/sponsor-enquiries/", sponsor_body(), format="multipart").status_code, 201)
            self.client.force_authenticate(self.admin)
            enquiry = models.SponsorEnquiry.objects.get()
            self.assertTrue(enquiry.logo)
            response = self.client.post(f"/api/admin/sponsor-enquiries/{enquiry.id}/convert/")
            self.assertEqual((response.data["tier"], response.data["shown"]), ("Main Sponsor", False))
            self.assertTrue(response.data["logo"])  # the logo from the form is already on the sponsor
            self.assertEqual(models.Sponsor.objects.get().logo.name, enquiry.logo.name)
        self.assertEqual(self.client.get("/api/public/sponsors/").data, [])

    def test_sponsor_enquiry_needs_a_real_logo(self):
        with media():
            self.assertEqual(self.client.post("/api/sponsor-enquiries/", sponsor_body(logo=None), format="multipart").status_code, 400)
            fake = SimpleUploadedFile("logo.png", b"not a picture", content_type="image/png")
            self.assertEqual(self.client.post("/api/sponsor-enquiries/", sponsor_body(logo=fake), format="multipart").status_code, 400)
            gif = SimpleUploadedFile("logo.gif", picture("GIF"), content_type="image/gif")
            self.assertEqual(self.client.post("/api/sponsor-enquiries/", sponsor_body(logo=gif), format="multipart").status_code, 400)
            jpg = SimpleUploadedFile("logo.jpg", picture("JPEG"), content_type="image/jpeg")
            self.assertEqual(self.client.post("/api/sponsor-enquiries/", sponsor_body(logo=jpg), format="multipart").status_code, 201)
        self.assertEqual(models.SponsorEnquiry.objects.count(), 1)


class PublicContentTests(Base):
    def test_content_shows_only_published_and_shown(self):
        self.event(title="Open", capacity=1)
        full = self.event(title="Full", capacity=1)
        models.Registration.objects.create(event=full, full_name="x", phone="1", email="x@x.com")
        self.event(title="Draft", status="Draft")
        models.News.objects.create(title="Hidden", date=timezone.localdate())
        models.Sponsor.objects.create(name="Hidden", shown=False)
        data = self.client.get("/api/public/content/").data
        self.assertEqual({e["title"]: e["full"] for e in data["events"]}, {"Open": False, "Full": True})
        self.assertEqual((data["news"], data["sponsors"]), ([], []))
        self.assertNotIn("membership_fee", data["settings"])
        self.assertNotIn("x@x.com", str(data))

    def test_admin_save_changes_public_content(self):
        event = self.event(title="Before")
        self.client.force_authenticate(self.admin)
        self.client.patch(f"/api/admin/events/{event.id}/", {"title": "After", "sample": True}, format="json")
        self.client.force_authenticate(None)
        row = self.client.get("/api/public/content/").data["events"][0]
        self.assertEqual((row["title"], row["sample"]), ("After", True))


class TelegramAlertTests(Base):
    FORMS = [
        ("/api/event-registrations/", lambda e: {"event_id": e.id, "full_name": "Dara <b>Sok</b>", "phone_number": "012 111", "email": "d@x.com", "consent": "on"}),
        ("/api/membership-applications/", lambda e: {"full_name": "Dara Sok", "date_of_birth": "2000-01-01", "phone_number": "012 111", "email": "d@x.com", "consent": "on"}),
        ("/api/sponsor-enquiries/", lambda e: sponsor_body(company_or_organisation="Acme", contact_person="Dara", phone_number="012 111", email="d@x.com")),
    ]

    def run_forms(self, **settings_override):
        sent = []

        class Now:  # runs the background job immediately
            def __init__(self, target, args, daemon): self.target, self.args = target, args
            def start(self): self.target(*self.args)

        event = self.event()
        with media(), override_settings(**settings_override), mock.patch("website.telegram.threading.Thread", Now), \
                mock.patch("website.telegram._post", side_effect=sent.append):
            for path, body in self.FORMS:
                with self.captureOnCommitCallbacks(execute=True):
                    self.assertEqual(self.client.post(path, body(event), format="multipart" if "sponsor" in path else "json").status_code, 201)
        return sent

    def test_alert_for_each_form_without_personal_details(self):
        sent = self.run_forms(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1", PUBLIC_SITE_URL="https://jci.example")
        self.assertEqual(len(sent), 3)
        self.assertRegex(sent[0], r'<a href="https://jci\.example/register\?event=\d+">View event</a>')
        joined = "\n".join(sent)
        self.assertIn("Name: Dara &lt;b&gt;Sok&lt;/b&gt;", joined)  # escaped
        self.assertIn("<b>🆕 New Membership Application</b>", joined)
        self.assertIn("Applicant: Dara Sok", joined)
        self.assertIn("Organisation: Acme", joined)
        self.assertIn("Event: Workshop", joined)
        for private in ("012 111", "d@x.com"):
            self.assertNotIn(private, joined)

    def test_nothing_sent_when_not_configured(self):
        self.assertEqual(self.run_forms(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID=""), [])

    def test_failure_does_not_break_the_form(self):
        class Now:
            def __init__(self, target, args, daemon): self.target, self.args = target, args
            def start(self): self.target(*self.args)

        event = self.event()
        with override_settings(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1"), mock.patch("website.telegram.threading.Thread", Now), \
                mock.patch("website.telegram._post", side_effect=OSError("down")), self.assertLogs("website.telegram", "WARNING") as logs:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.FORMS[1][0], self.FORMS[1][1](event), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(MembershipApplication.objects.count(), 1)
        self.assertNotIn("t/sendMessage", str(logs.output))


class AdminFlowTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.admin)

    def test_search_registrations_board_and_applications(self):
        from membership.models import MembershipApplication
        event = self.event(title="Leadership Day")
        models.Registration.objects.create(event=event, full_name="Dara Sok", phone="012 111", email="dara@x.com", organisation="Acme School")
        models.Registration.objects.create(event=event, full_name="Lina Chan", phone="012 222", email="lina@x.com")
        names = lambda url: [r.get("full_name") or r.get("name") for r in self.client.get(url).data["results"]]
        self.assertEqual(names("/api/admin/registrations/?search=acme"), ["Dara Sok"])
        self.assertEqual(names("/api/admin/registrations/?search=lina@"), ["Lina Chan"])
        self.assertEqual(len(names("/api/admin/registrations/?search=leadership")), 2)
        year = models.BoardYear.objects.create(year=2030)
        models.BoardMember.objects.create(year=year, name="Mony Treasurer", role="Treasurer")
        models.BoardMember.objects.create(year=year, name="Sovan", role="Director")
        self.assertEqual(names("/api/admin/board-members/?year=2030&search=treasurer"), ["Mony Treasurer"])
        MembershipApplication.objects.create(full_name="Pich Reach", phone="099 333", email="pich@x.com", dob="2000-01-01")
        MembershipApplication.objects.create(full_name="Other", phone="099 444", email="o@x.com", dob="2000-01-01")
        data = self.client.get("/api/admin/applications/?search=099 333").data
        self.assertEqual([a["full_name"] for a in data["results"]], ["Pich Reach"])
        self.assertEqual(data["counts"]["All"], 1)

    def test_event_counts_and_filtering(self):
        event = self.event()
        self.event(title="Hidden", status="Draft")
        models.Registration.objects.create(event=event, full_name="x", phone="1", email="x@x.com")
        models.Registration.objects.create(event=event, full_name="y", phone="1", email="y@x.com", status="Cancelled")
        data = self.client.get("/api/admin/events/?status=Published").data
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["counts"], {"Published": 1, "Draft": 1, "All": 2})
        self.assertEqual(data["results"][0]["registered"], 1)
        self.assertEqual(self.client.delete(f"/api/admin/events/{event.id}/").status_code, 409)
        # editing a record must work while a list filter is in the URL
        self.assertEqual(self.client.patch(f"/api/admin/events/{event.id}/?status=Draft", {"venue": "Hall"}).status_code, 200)

    def test_upcoming_events_come_first(self):
        self.event(title="Past", date=timezone.localdate() - timedelta(days=3))
        self.event(title="Later", date=timezone.localdate() + timedelta(days=30))
        self.event(title="Soon")
        rows = self.client.get("/api/admin/events/").data["results"]
        self.assertEqual([r["title"] for r in rows], ["Soon", "Later", "Past"])

    def test_default_fee_for_treasurer(self):
        self.client.force_authenticate(self.user("Treasurer"))
        self.assertEqual(self.client.get("/api/admin/payments/defaults/").data["membership_fee"], 40)

    def test_csv_export_blocks_formulas_and_keeps_khmer(self):
        Member.objects.create(name='=HYPERLINK("x")', name_kh="សាត", phone="012")
        text = self.client.get("/api/admin/members/export/").content.decode("utf-8-sig")
        self.assertIn("'=HYPERLINK", text)
        self.assertIn("សាត", text)

    def test_president_message_publish(self):
        year = models.BoardYear.objects.create(year=2026)
        president = models.BoardMember.objects.create(year=year, name="P", role="2026 Local President")
        url = "/api/admin/president-message/?year=2026"
        self.assertEqual(self.client.get(url).data["president"], president.id)
        self.assertEqual(self.client.patch(url, {"action": "publish"}, format="json").status_code, 400)
        body = {"action": "publish", "head_en": "Hello", "body_en": "World"}
        self.assertEqual(self.client.patch(url, body, format="json").data["status"], "Published")
        self.assertEqual(self.client.get("/api/public/president-message/").data["head_en"], "Hello")
        self.client.patch(url, {"action": "draft"}, format="json")
        self.assertIsNone(self.client.get("/api/public/president-message/").data)

    def test_board_member_profile_fields(self):
        models.BoardYear.objects.create(year=2026)
        body = {"year": 2026, "name": "Ruos", "role": "President", "group": "Executive officers", "occupation": "Banker",
                "member_since": 2019, "contact": "012 345 678", "bio": "Line one.\n\nLine two.", "bio_kh": "សាត"}
        made = self.client.post("/api/admin/board-members/", body)
        self.assertEqual(made.status_code, 201, made.data)
        row = next(r for r in self.client.get("/api/public/content/").data["board"] if r["name"] == "Ruos")
        self.assertEqual((row["occupation"], row["member_since"], row["contact"]), ("Banker", 2019, "012 345 678"))
        self.assertEqual(row["bio_kh"], "សាត")
        blank = self.client.post("/api/admin/board-members/", {"year": 2026, "name": "Sok", "role": "Director", "group": "Directors"})
        self.assertEqual(blank.status_code, 201)
        self.assertIsNone(blank.data["member_since"])

    def test_board_years(self):
        models.BoardYear.objects.create(year=2026)
        self.assertEqual(self.client.post("/api/admin/board-years/").data["year"], 2027)
        year = models.BoardYear.objects.get(year=2026)
        models.BoardMember.objects.create(year=year, name="P", role="Director")
        self.assertEqual(self.client.delete(f"/api/admin/board-years/{year.id}/").status_code, 409)

    def test_payments(self):
        member = Member.objects.create(name="M", phone="1")
        row = {"member": member.id, "amount": "40", "date": "2026-12-01", "status": "Pending"}
        created = self.client.post("/api/admin/payments/", row)
        self.assertEqual(created.status_code, 201)
        self.client.post(f"/api/admin/payments/{created.data['id']}/mark-paid/")
        self.assertEqual(Payment.objects.get().status, "Paid")
        self.assertEqual(self.client.post("/api/admin/payments/", {**row, "amount": "-5"}).status_code, 400)
        self.assertEqual(self.client.delete(f"/api/admin/members/{member.id}/").status_code, 409)

    def test_seed_command(self):
        from django.core.management import call_command
        from django.test import override_settings
        import tempfile

        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            call_command("seed_demo", samples=True, verbosity=0)
        self.assertEqual(models.BoardMember.objects.count(), 36)
        self.assertTrue(Member.objects.exists())
        self.assertEqual(self.client.get("/api/admin/dashboard/").status_code, 200)


class EventPhotoTests(Base):
    def test_admin_uploads_event_photo_and_website_gets_its_address(self):
        import io, tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buf = io.BytesIO(); Image.new("RGB", (10, 10), "blue").save(buf, "PNG")
        self.client.force_authenticate(self.admin)
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            created = self.client.post("/api/admin/events/", {
                "title": "Photo event", "date": str(timezone.localdate() + timedelta(days=5)), "capacity": 10, "status": "Published",
                "category": "Training", "image": SimpleUploadedFile("pic.png", buf.getvalue(), "image/png"),
            }, format="multipart")
            self.assertEqual(created.status_code, 201, created.data)
            self.assertIn("events/", created.data["image"])
            self.client.force_authenticate(None)
            row = self.client.get("/api/public/content/").json()["events"][0]
            self.assertTrue(row["image"].startswith("http") and "events/" in row["image"])


class BannerTests(Base):
    def png(self, name="b.png"):
        import io
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buf = io.BytesIO(); Image.new("RGB", (20, 10), "navy").save(buf, "PNG")
        return SimpleUploadedFile(name, buf.getvalue(), "image/png")

    def make(self, **extra):
        return models.Banner.objects.create(image=self.png(), **extra)

    def test_public_shows_only_live_banners_in_order_without_private_fields(self):
        import tempfile
        today = timezone.localdate()
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            self.make(title="Second", order=2)
            self.make(title="First", order=1, start_date=today - timedelta(days=1), end_date=today)
            self.make(title="Hidden", active=False)
            self.make(title="Future", start_date=today + timedelta(days=1))
            self.make(title="Over", end_date=today - timedelta(days=1))
            rows = self.client.get("/api/public/content/").json()["banners"]
        self.assertEqual([r["title"] for r in rows], ["First", "Second"])
        self.assertTrue(rows[0]["image"].startswith("http"))
        self.assertNotIn("active", rows[0])
        self.assertNotIn("start_date", rows[0])

    def test_spotlight_style_is_public_and_defaults_to_photo(self):
        import tempfile
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            self.make(title="Plain", order=1)
            self.make(title="Spot", order=2, style="spotlight")
            rows = self.client.get("/api/public/content/").json()["banners"]
        self.assertEqual([r["style"] for r in rows], ["photo", "spotlight"])

    def test_spotlight_extra_portraits(self):
        import tempfile
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            self.make(title="Spot", style="spotlight", image2=self.png("c.png"), image3=self.png("d.png"))
            self.make(title="Plain", order=2, image2=self.png("e.png"))
            rows = self.client.get("/api/public/content/").json()["banners"]
        self.assertEqual(len(rows[0]["images"]), 3)
        self.assertEqual(len(rows[1]["images"]), 1)  # extra portraits belong to Spotlight only

    def test_extra_portrait_can_be_removed(self):
        import tempfile
        self.client.force_authenticate(self.admin)
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            banner = self.make(title="Spot", style="spotlight", image2=self.png("c.png"))
            url = f"/api/admin/banners/{banner.id}/"
            self.assertEqual(self.client.patch(url, {"image2": None}, format="json").status_code, 200)
            self.assertEqual(len(self.client.get("/api/public/content/").json()["banners"][0]["images"]), 1)
            banner.image3 = self.png("d.png"); banner.save()
            # the admin form sends an empty value with multipart when a photo is removed
            self.assertEqual(self.client.patch(url, {"image3": ""}, format="multipart").status_code, 200)
            banner.refresh_from_db()
            self.assertFalse(banner.image3)
            self.assertTrue(banner.image)  # the main photo stays

    def test_pictures_are_resized_only_on_cloudinary(self):
        from website.images import resized
        url = "https://res.cloudinary.com/demo/image/upload/v1/media/board/a.jpg"
        self.assertEqual(resized(url, 480), "https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,w_480,c_limit/v1/media/board/a.jpg")
        self.assertEqual(resized(resized(url, 480), 900), resized(url, 480))  # never sized twice
        self.assertEqual(resized("http://x/media/a.jpg", 480), "http://x/media/a.jpg")
        self.assertEqual(resized("", 480), "")
        self.assertIsNone(resized(None, 480))

    def test_at_most_five_public_banners(self):
        import tempfile
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            for i in range(7):
                self.make(title=f"B{i}", order=i)
            self.assertEqual(len(self.client.get("/api/public/content/").json()["banners"]), 5)

    def test_admin_can_add_edit_and_see_state(self):
        import tempfile
        self.client.force_authenticate(self.admin)
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            created = self.client.post("/api/admin/banners/", {
                "image": self.png(), "active": "true", "title": "Join us", "button_text": "Apply", "button_link": "/join", "focus": "left", "order": 1,
            }, format="multipart")
            self.assertEqual(created.status_code, 201, created.data)
            self.assertEqual(created.data["state"], "Live")
            changed = self.client.patch(f"/api/admin/banners/{created.data['id']}/", {"active": False}, format="json")
            self.assertEqual(changed.data["state"], "Hidden")

    def test_validation(self):
        import tempfile
        self.client.force_authenticate(self.admin)
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            def post(**data):
                return self.client.post("/api/admin/banners/", {"image": self.png(), **data}, format="multipart")
            self.assertEqual(post(button_link="javascript:alert(1)").status_code, 400)
            self.assertEqual(post(button_text="Go").status_code, 400)  # button without a link
            self.assertEqual(post(start_date="2026-05-02", end_date="2026-05-01").status_code, 400)
            self.assertEqual(self.client.post("/api/admin/banners/", {"title": "No photo"}, format="multipart").status_code, 400)

    def test_needs_content_permission(self):
        self.assertEqual(self.client.get("/api/admin/banners/").status_code, 401)
        self.client.force_authenticate(self.user("Treasurer"))
        self.assertEqual(self.client.get("/api/admin/banners/").status_code, 403)


class AboutPageTests(Base):
    def test_about_is_editable_and_public(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch("/api/admin/about/", {"vision": "A new vision", "item2_title": "Service"}, format="json").status_code, 200)
        self.client.post("/api/admin/about-milestones/", {"label": "2027", "text": "Next step", "order": 2}, format="json")
        self.client.post("/api/admin/about-milestones/", {"label": "2020", "text": "Founded", "order": 1}, format="json")
        self.client.force_authenticate(None)
        about = self.client.get("/api/public/content/").json()["about"]
        self.assertEqual(about["vision"], "A new vision")
        self.assertEqual(about["intro"], "")  # blank: the website keeps its own wording
        self.assertEqual([m["label"] for m in about["milestones"]], ["2020", "2027"])

    def test_about_needs_the_content_area(self):
        self.client.force_authenticate(self.user("Treasurer"))
        self.assertEqual(self.client.get("/api/admin/about/").status_code, 403)


class ProfileTests(Base):
    def test_user_can_change_own_name_and_photo_only(self):
        import io, tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        buffer = io.BytesIO(); Image.new("RGB", (4, 4)).save(buffer, "PNG")
        editor = self.user("Editor")
        self.client.force_authenticate(editor)
        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            photo = SimpleUploadedFile("me.png", buffer.getvalue(), content_type="image/png")
            response = self.client.patch("/api/auth/me/", {"name": "New Name", "role": "Administrator", "photo": photo}, format="multipart")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["photo"])
            editor.refresh_from_db()
            self.assertEqual((editor.name, editor.role), ("New Name", "Editor"))  # the role cannot be changed here
            self.assertEqual(self.client.patch("/api/auth/me/", {"photo": ""}, format="multipart").status_code, 200)
            editor.refresh_from_db()
            self.assertFalse(editor.photo)


class VisitorTests(Base):
    def visit(self, country, **headers):
        return self.client.post("/api/public/visit/", {"country": country}, format="json", **headers)

    def test_visits_are_counted_per_country_and_day(self):
        for code in ("kh", "KH", "TH", "nonsense", "XX", ""):
            self.assertEqual(self.visit(code).status_code, 204)
        rows = {r.country: r.count for r in models.VisitDay.objects.all()}
        self.assertEqual(rows, {"KH": 2, "TH": 1, "ZZ": 3})

    def test_key_is_required_when_configured(self):
        with self.settings(VISIT_INGEST_KEY="s3cret"):
            self.assertEqual(self.visit("KH").status_code, 403)
            self.assertEqual(self.visit("KH", HTTP_X_VISIT_KEY="wrong").status_code, 403)
            self.assertEqual(self.visit("KH", HTTP_X_VISIT_KEY="s3cret").status_code, 204)
        self.assertEqual(models.VisitDay.objects.get().count, 1)

    def test_admin_sees_totals_shares_and_trend(self):
        today = timezone.localdate()
        make = lambda ago, code, n: models.VisitDay.objects.create(date=today - timedelta(days=ago), country=code, count=n)
        make(0, "KH", 6); make(3, "KH", 2); make(2, "TH", 2); make(1, "ZZ", 1)
        make(20, "KH", 50)   # outside 7 days, inside 30
        make(10, "US", 5)    # previous 7-day window
        self.client.force_authenticate(self.admin)
        week = self.client.get("/api/admin/visitors/?days=7").json()
        self.assertEqual((week["total"], week["previous_total"], week["country_count"]), (11, 5, 2))  # ZZ is not a country
        self.assertEqual([(c["code"], c["count"]) for c in week["countries"]], [("KH", 8), ("TH", 2), ("ZZ", 1)])
        self.assertEqual(week["countries"][0]["share"], 72.7)
        self.assertEqual(len(week["daily"]), 7)
        self.assertEqual(week["daily"][-1]["count"], 6)
        self.assertEqual(self.client.get("/api/admin/visitors/?days=30").json()["total"], 66)
        self.assertEqual(self.client.get("/api/admin/visitors/?days=abc").json()["days"], 30)

    def test_only_administrators_can_see_visitors(self):
        self.assertEqual(self.client.get("/api/admin/visitors/").status_code, 401)
        self.client.force_authenticate(self.user("Editor"))
        self.assertEqual(self.client.get("/api/admin/visitors/").status_code, 403)

    def test_public_site_gets_countries_only_when_switched_on(self):
        for code in ("KH", "KH", "TH", "nonsense"):
            self.visit(code)
        self.assertIsNone(self.client.get("/api/public/content/").json()["visitors"])  # off by default
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch("/api/admin/settings/", {"show_visitors": True}, format="json").status_code, 200)
        self.client.force_authenticate(None)
        shown = self.client.get("/api/public/content/").json()["visitors"]
        self.assertEqual(shown, {"count": 2, "countries": ["KH", "TH"]})  # unknown visits are not a country


class VisitDetailTests(Base):
    BODY = {"country": "KH", "city": "Phnom Penh", "region": "Phnom Penh", "continent": "AS", "timezone": "Asia/Phnom_Penh",
            "network": "Cellcard", "device": "phone", "browser": "Chrome", "os": "Android", "language": "km-KH",
            "screen": "0-399", "referrer": "https://l.facebook.com/l.php?u=x", "own_host": "site.test", "returning": False}

    def visit(self, **extra):
        return self.client.post("/api/public/visit/", {**self.BODY, **extra}, format="json")

    def event(self, kind, value):
        return self.client.post("/api/public/visit/event/", {"type": kind, "value": value}, format="json")

    def stats(self):
        self.client.force_authenticate(self.admin)
        return self.client.get("/api/admin/visitors/?days=7").json()["details"]

    def test_a_visit_adds_one_to_each_detail(self):
        self.assertEqual(self.visit().status_code, 204)
        self.visit(device="computer", browser="Brave", os="Plan9", returning=True, referrer="", language="en-US", city="")
        d = self.stats()
        label = lambda kind: {i["label"]: i["count"] for i in d[kind]["items"]}
        self.assertEqual(label("city"), {"Phnom Penh, KH": 1})
        self.assertEqual(label("continent"), {"AS": 2})
        self.assertEqual(label("device"), {"phone": 1, "computer": 1})
        self.assertEqual(label("browser"), {"Chrome": 1, "Other": 1})
        self.assertEqual(label("system"), {"Android": 1, "Other": 1})
        self.assertEqual(label("language"), {"km": 1, "en": 1})
        self.assertEqual(label("source"), {"Facebook": 1, "Direct": 1})
        self.assertEqual(label("visitor"), {"New": 1, "Returning": 1})
        self.assertEqual(label("network"), {"Cellcard": 2})

    def test_nonsense_is_dropped_not_stored(self):
        self.visit(device="<script>", continent="ZZZ", timezone="a b; drop", screen="huge", language="x", city="A" * 500)
        d = self.stats()
        self.assertEqual(d["device"]["items"], [])
        self.assertEqual(d["continent"]["items"], [])
        self.assertEqual(d["timezone"]["items"], [])
        self.assertEqual(d["screen"]["items"], [])
        self.assertEqual(d["language"]["items"], [])
        self.assertLessEqual(len(d["city"]["items"][0]["label"]), 70)

    def test_own_site_and_search_engines_are_named(self):
        for ref in ("https://site.test/news", "https://www.google.com.kh/", "https://t.me/x", "https://example.org/a"):
            self.visit(referrer=ref)
        items = {i["label"]: i["count"] for i in self.stats()["source"]["items"]}
        self.assertEqual(items, {"Direct": 1, "Google": 1, "Telegram": 1, "example.org": 1})

    def test_events_pages_clicks_and_time(self):
        for kind, value in (("page", "/news?x=1#top"), ("page", "/news/"), ("page", "/join"), ("click", "become-member"),
                            ("click", "Bad Name!"), ("time", 5), ("time", 95), ("time", 99999), ("nope", "x"), ("page", "http://evil")):
            self.assertEqual(self.event(kind, value).status_code, 204)
        d = self.stats()
        self.assertEqual({i["label"]: i["count"] for i in d["page"]["items"]}, {"/news": 2, "/join": 1})
        self.assertEqual([i["label"] for i in d["click"]["items"]], ["become-member"])
        self.assertEqual([i["label"] for i in d["time"]["items"]], ["Under 10 seconds", "1 to 3 minutes"])  # in order, a day-long tab ignored

    def test_events_need_the_key_too(self):
        with self.settings(VISIT_INGEST_KEY="s3cret"):
            self.assertEqual(self.event("page", "/").status_code, 403)
            ok = self.client.post("/api/public/visit/event/", {"type": "page", "value": "/"}, format="json", HTTP_X_VISIT_KEY="s3cret")
            self.assertEqual(ok.status_code, 204)

    def test_a_flood_of_new_labels_stops_at_the_daily_cap(self):
        from website import visitstats
        with self.settings(VISIT_INGEST_KEY="k"):  # with a key there is no per-address limit to get in the way
            send = lambda path: self.client.post("/api/public/visit/event/", {"type": "page", "value": path}, format="json", HTTP_X_VISIT_KEY="k")
            for i in range(visitstats.DAILY_LABEL_CAP + 20):
                send(f"/p{i}")
            self.assertEqual(models.VisitStat.objects.filter(kind="page").count(), visitstats.DAILY_LABEL_CAP)
            send("/p0")  # a label already there keeps counting
        self.assertEqual(models.VisitStat.objects.get(kind="page", label="/p0").count, 2)

    def test_old_style_visit_with_only_a_country_still_works(self):
        self.assertEqual(self.client.post("/api/public/visit/", {"country": "TH"}, format="json").status_code, 204)
        self.assertEqual(models.VisitDay.objects.get().count, 1)
        self.assertEqual(models.VisitStat.objects.filter(kind="source").get().label, "Direct")


class EventExtrasTests(Base):
    def upload(self, event, kind="PNG", name="a.png"):
        from django.core.files.uploadedfile import SimpleUploadedFile
        return self.client.post("/api/admin/event-photos/", {"event": event.id, "image": SimpleUploadedFile(name, picture(kind), content_type="image/png")}, format="multipart")

    def public_event(self, title):
        return next(e for e in self.client.get("/api/public/content/").json()["events"] if e["title"] == title)

    def test_spots_left_and_map_link_are_public(self):
        event = self.event(title="Training", status="Published", capacity=3, map_url="https://maps.app.goo.gl/x")
        for n in range(2):
            models.Registration.objects.create(event=event, full_name=f"P{n}", phone="1", email=f"p{n}@x.com")
        models.Registration.objects.create(event=event, full_name="Gone", phone="1", email="g@x.com", status="Cancelled")
        shown = self.public_event("Training")
        self.assertEqual((shown["spots_left"], shown["full"], shown["map_url"]), (1, False, "https://maps.app.goo.gl/x"))
        models.Registration.objects.create(event=event, full_name="Last", phone="1", email="l@x.com")
        self.assertEqual((self.public_event("Training")["spots_left"], self.public_event("Training")["full"]), (0, True))

    def test_ticket_price_is_public_and_free_events_have_none(self):
        self.event(title="Paid", status="Published", ticket_price="25.50")
        self.event(title="Zero", status="Published", ticket_price="0")
        self.event(title="Blank", status="Published")
        self.assertEqual(self.public_event("Paid")["ticket_price"], "25.50")
        self.assertIsNone(self.public_event("Zero")["ticket_price"])
        self.assertIsNone(self.public_event("Blank")["ticket_price"])

    @media()
    def test_admin_uploads_photos_and_they_show_on_the_website(self):
        event = self.event(title="Done", status="Published")
        self.assertEqual(self.upload(event).status_code, 401)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.upload(event).status_code, 201)
        self.assertEqual(self.upload(event, name="b.png").status_code, 201)
        listed = self.client.get(f"/api/admin/event-photos/?event={event.id}&page_size=50").json()
        self.assertEqual(listed["count"], 2)
        self.client.force_authenticate(None)
        photos = self.public_event("Done")["photos"]
        self.assertEqual(len(photos), 2)
        self.assertTrue(photos[0]["thumb"].startswith("http") and photos[0]["url"].startswith("http"))

    @media()
    def test_photos_of_a_draft_event_are_not_public_and_non_images_are_refused(self):
        draft = self.event(title="Secret", status="Draft")
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.upload(draft).status_code, 201)
        bad = self.client.post("/api/admin/event-photos/", {"event": draft.id, "image": SimpleUploadedFileText()}, format="multipart")
        self.assertEqual(bad.status_code, 400)
        self.client.force_authenticate(None)
        self.assertNotIn("Secret", str(self.client.get("/api/public/content/").json()))

    @media()
    def test_an_album_has_a_limit_and_photos_can_be_deleted(self):
        event = self.event(title="Big", status="Published")
        self.client.force_authenticate(self.admin)
        for _ in range(models.EventPhoto.MAX_PER_EVENT):
            self.assertEqual(self.upload(event).status_code, 201)
        self.assertEqual(self.upload(event).status_code, 400)
        first = models.EventPhoto.objects.first()
        self.assertEqual(self.client.delete(f"/api/admin/event-photos/{first.id}/").status_code, 204)
        self.assertEqual(self.upload(event).status_code, 201)

    @media()
    def test_only_event_managers_can_touch_photos(self):
        event = self.event(title="E", status="Published")
        self.client.force_authenticate(self.user("Treasurer"))  # no access to the events area
        self.assertEqual(self.client.get("/api/admin/event-photos/").status_code, 403)


def SimpleUploadedFileText():
    from django.core.files.uploadedfile import SimpleUploadedFile
    return SimpleUploadedFile("x.png", b"not a picture", content_type="image/png")


class StudentDiscountTests(Base):
    def apply(self, **extra):
        body = {"full_name": "New Person", "name_in_khmer": "", "date_of_birth": "2000-01-01", "phone_number": "012", "email": "n@x.com",
                "area_that_interests": "Community Impact", "why_do_you": "", "consent": "on", **extra}
        return self.client.post("/api/membership-applications/", body, format="json")

    def test_student_pays_the_discounted_fee_from_settings(self):
        settings = models.SiteSettings.load()
        settings.membership_fee, settings.student_discount_percent = 40, 50
        settings.save()
        self.assertEqual(self.apply(you_are="Student", school_or_company="RUPP").status_code, 201)
        self.assertEqual(self.apply(you_are="Company staff", school_or_company="ABC", email="b@x.com").status_code, 201)
        student, staff = MembershipApplication.objects.order_by("id")
        self.assertEqual((student.applicant_type, student.organisation, str(student.fee), student.occupation), ("Student", "RUPP", "20.00", "Student, RUPP"))
        self.assertEqual((staff.applicant_type, str(staff.fee)), ("Company staff", "40.00"))

    def test_discount_percent_and_fee_are_read_from_settings(self):
        settings = models.SiteSettings.load()
        settings.membership_fee, settings.student_discount_percent = 45, 30
        settings.save()
        self.apply(you_are="Student", school_or_company="RUPP")
        self.assertEqual(str(MembershipApplication.objects.get().fee), "31.50")  # 45 less 30%
        info = self.client.get("/api/public/content/").json()["settings"]
        self.assertEqual(info["membership"], {"fee": "45.00", "student_fee": "31.50", "student_discount_percent": 30})
        self.assertNotIn("membership_fee", info)

    def test_fee_kept_when_settings_change_later(self):
        self.apply(you_are="Student", school_or_company="RUPP")
        settings = models.SiteSettings.load()
        settings.membership_fee = 100
        settings.save()
        self.assertEqual(str(MembershipApplication.objects.get().fee), "20.00")

    def test_student_must_name_a_school_and_type_must_be_known(self):
        self.assertEqual(self.apply(you_are="Student").status_code, 400)
        self.assertEqual(self.apply(you_are="Astronaut", school_or_company="X").status_code, 400)

    def test_old_form_without_you_are_still_works(self):
        self.assertEqual(self.apply(occupation_company="Banker").status_code, 201)
        application = MembershipApplication.objects.get()
        self.assertEqual((application.applicant_type, application.organisation, str(application.fee)), ("Other", "Banker", "40.00"))

    def test_discount_can_be_changed_and_is_limited_to_100(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch("/api/admin/settings/", {"student_discount_percent": 25}, format="json").status_code, 200)
        self.assertEqual(self.client.patch("/api/admin/settings/", {"student_discount_percent": 150}, format="json").status_code, 400)


class MemberStoryTests(Base):
    def story(self, **extra):
        return {"name": "Member", "quote": "It changed how I speak in public.", "shown": True, **extra}

    def test_admin_manages_stories_and_only_shown_ones_are_public(self):
        self.assertEqual(self.client.post("/api/admin/member-stories/", self.story()).status_code, 401)
        self.client.force_authenticate(self.admin)
        made = self.client.post("/api/admin/member-stories/", self.story(detail="Member since 2024", quote_kh="ខ្មែរ"))
        self.assertEqual(made.status_code, 201)
        self.assertEqual(self.client.post("/api/admin/member-stories/", self.story(name="Hidden", shown=False)).status_code, 201)
        self.assertEqual(self.client.get("/api/admin/member-stories/").json()["count"], 2)
        self.client.force_authenticate(None)
        stories = self.client.get("/api/public/content/").json()["stories"]
        self.assertEqual([s["name"] for s in stories], ["Member"])
        self.assertEqual(stories[0]["quote_kh"], "ខ្មែរ")

    def test_the_quote_is_required_and_has_a_limit(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post("/api/admin/member-stories/", self.story(quote="")).status_code, 400)
        self.assertEqual(self.client.post("/api/admin/member-stories/", self.story(quote="x" * 401)).status_code, 400)

    def test_content_editors_only(self):
        self.client.force_authenticate(self.user("Treasurer"))  # no access to website content
        self.assertEqual(self.client.get("/api/admin/member-stories/").status_code, 403)
        self.client.force_authenticate(self.user("Editor"))
        self.assertEqual(self.client.get("/api/admin/member-stories/").status_code, 200)


class EventDescriptionTests(Base):
    def test_description_is_saved_and_public(self):
        self.client.force_authenticate(self.admin)
        made = self.client.post("/api/admin/events/", {"title": "Forum", "date": "2027-05-01", "capacity": 10, "status": "Published",
                                                       "description": "A day of talks.", "description_kh": "ខ្មែរ"})
        self.assertEqual(made.status_code, 201, made.content)
        self.client.force_authenticate(None)
        shown = next(e for e in self.client.get("/api/public/content/").json()["events"] if e["title"] == "Forum")
        self.assertEqual((shown["description"], shown["description_kh"]), ("A day of talks.", "ខ្មែរ"))


class ContactMessageTests(Base):
    def body(self, **extra):
        return {"name": "Dara <b>Sok</b>", "email": "d@x.com", "phone_number": "012 111", "message": "Do you meet on Saturdays? My secret.", "consent": "on", **extra}

    def test_public_form_saves_and_alert_has_name_only(self):
        sent = []

        class Now:
            def __init__(self, target, args, daemon): self.target, self.args = target, args
            def start(self): self.target(*self.args)

        with override_settings(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1"), mock.patch("website.telegram.threading.Thread", Now), \
                mock.patch("website.telegram._post", side_effect=sent.append), self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post("/api/contact-messages/", self.body(), format="json").status_code, 201)
        self.assertEqual(models.ContactMessage.objects.get().status, "New")
        self.assertEqual(len(sent), 1)
        self.assertIn("From: Dara &lt;b&gt;Sok&lt;/b&gt;", sent[0])
        for private in ("d@x.com", "012 111", "secret"):
            self.assertNotIn(private, sent[0])

    def test_form_checks_the_fields(self):
        for bad in ({"message": ""}, {"email": "nope"}, {"name": ""}, {"consent": ""}, {"message": "x" * 3001}):
            self.assertEqual(self.client.post("/api/contact-messages/", self.body(**bad), format="json").status_code, 400, bad)
        self.assertEqual(models.ContactMessage.objects.count(), 0)

    def test_admin_reads_marks_and_deletes(self):
        message = models.ContactMessage.objects.create(name="A", email="a@x.com", message="Hi")
        self.assertEqual(self.client.get("/api/admin/contact-messages/").status_code, 401)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/admin/contact-messages/").json()["counts"]["New"], 1)
        self.assertEqual(self.client.get("/api/admin/dashboard/").json()["badges"]["messages"], 1)
        self.assertEqual(self.client.post(f"/api/admin/contact-messages/{message.id}/replied/").json()["status"], "Replied")
        self.assertEqual(self.client.get("/api/admin/dashboard/").json()["badges"]["messages"], 0)
        self.assertEqual(self.client.post(f"/api/admin/contact-messages/{message.id}/mark-new/").json()["status"], "New")
        self.assertEqual(self.client.post("/api/admin/contact-messages/", {"name": "x"}).status_code, 405)
        self.assertEqual(self.client.patch(f"/api/admin/contact-messages/{message.id}/", {"message": "Changed"}).status_code, 405)
        self.assertEqual(self.client.delete(f"/api/admin/contact-messages/{message.id}/").status_code, 204)

    def test_content_editors_only(self):
        self.client.force_authenticate(self.user("Treasurer"))
        self.assertEqual(self.client.get("/api/admin/contact-messages/").status_code, 403)
        self.client.force_authenticate(self.user("Editor"))
        self.assertEqual(self.client.get("/api/admin/contact-messages/").status_code, 200)


class YoutubeLinkTests(Base):
    GOOD = ["https://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://youtu.be/dQw4w9WgXcQ", "https://www.youtube.com/shorts/abc123", ""]
    BAD = ["https://vimeo.com/123", "https://evil.example/watch?v=1", "https://youtube.com.evil.example/watch?v=1", "javascript:alert(1)"]

    def test_only_youtube_links_are_accepted_on_each_page(self):
        self.client.force_authenticate(self.admin)
        make = {
            "events": {"title": "E", "date": "2030-01-01", "status": "Draft", "capacity": 5},
            "projects": {"title": "P", "area": "Community Impact", "status": "Planned"},
            "news": {"title": "N", "date": "2026-12-06", "status": "Draft"},
        }
        for path, body in make.items():
            for url in self.GOOD:
                self.assertEqual(self.client.post(f"/api/admin/{path}/", {**body, "video_url": url}).status_code, 201, (path, url))
            for url in self.BAD:
                self.assertEqual(self.client.post(f"/api/admin/{path}/", {**body, "video_url": url}).status_code, 400, (path, url))
        for url in self.GOOD:
            self.assertEqual(self.client.patch("/api/admin/about/", {"video_url": url}, format="json").status_code, 200, url)
        for url in self.BAD:
            self.assertEqual(self.client.patch("/api/admin/about/", {"video_url": url}, format="json").status_code, 400, url)

    def test_video_is_in_the_public_content(self):
        url = self.GOOD[0]
        self.event(video_url=url)
        models.News.objects.create(title="N", date="2026-12-06", status="Published", video_url=url)
        models.Project.objects.create(title="P", video_url=url)
        about = models.AboutPage.load(); about.video_url = url; about.save()
        data = self.client.get("/api/public/content/").json()
        self.assertEqual(data["events"][0]["video_url"], url)
        self.assertEqual(data["news"][0]["video_url"], url)
        self.assertEqual(data["projects"][0]["video_url"], url)
        self.assertEqual(data["about"]["video_url"], url)


class RegistrationReferenceTests(Base):
    def register(self, event, **extra):
        body = {"event_id": event.id, "full_name": "Dara", "phone_number": "012", "email": "d@x.com", "consent": "on", **extra}
        return self.client.post("/api/event-registrations/", body, format="json")

    def test_new_registration_gets_a_reference_and_a_repeat_is_refused_without_a_code(self):
        event = self.event(capacity=5)
        first = self.register(event)
        reference = first.json()["reference"]
        self.assertRegex(reference, r"^JCI-[A-HJKMNP-Z2-9]{8}$")
        self.assertEqual(event.registrations.get().code, reference)
        again = self.register(event)  # same email: refused, and the first person's code is not given out
        self.assertEqual(again.status_code, 400)
        self.assertNotIn("reference", again.json())
        other = self.register(event, email="e@x.com").json()["reference"]
        self.assertNotEqual(other, reference)

    def test_staff_see_and_search_the_reference(self):
        event = self.event(capacity=5)
        reference = self.register(event).json()["reference"]
        self.client.force_authenticate(self.admin)
        rows = self.client.get(f"/api/admin/registrations/?search={reference.lower()}").json()["results"]
        self.assertEqual([r["code"] for r in rows], [reference])
        row = rows[0]
        self.assertEqual(self.client.patch(f"/api/admin/registrations/{row['id']}/", {"code": "JCI-HACKED00"}, format="json").json()["code"], reference)


class HealthTests(Base):
    def test_health_needs_no_login_and_skips_the_database(self):
        with self.assertNumQueries(0):
            response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_can_check_the_database(self):
        response = self.client.get("/api/health/?db=1")
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})


class RegistrationPaymentTests(Base):
    def register(self, event, **extra):
        body = {"event_id": event.id, "full_name": "Dara", "phone_number": "012", "email": "d@x.com", "consent": "on", **extra}
        return self.client.post("/api/event-registrations/", body, format="json")

    def test_free_event_registration_is_free_with_no_amount(self):
        for price in (None, 0):
            event = self.event(capacity=5, ticket_price=price)
            self.register(event)
            row = event.registrations.get()
            self.assertEqual((row.payment_status, row.amount), ("Free", None))

    def test_paid_event_registration_waits_for_payment_and_keeps_the_price_it_had(self):
        event = self.event(capacity=5, ticket_price="5.00")
        self.register(event)
        event.ticket_price = "9.00"  # a later price change must not touch earlier registrations
        event.save()
        row = event.registrations.get()
        self.assertEqual((row.payment_status, str(row.amount), row.paid_at), ("Awaiting payment", "5.00", None))

    def test_members_and_students_pay_their_own_price_and_guests_the_ticket_price(self):
        event = self.event(capacity=9, ticket_price="20.00", member_price="12.00", student_price="0")
        for n, kind in enumerate(["JCI member", "Student", "Guest", ""]):
            self.register(event, email=f"p{n}@x.com", you_are=kind)
        got = {r.attendee_type: (r.amount and str(r.amount), r.payment_status) for r in event.registrations.all()}
        self.assertEqual(got["JCI member"], ("12.00", "Awaiting payment"))
        self.assertEqual(got["Student"], (None, "Free"))  # 0 means free for students
        self.assertEqual(got["Guest"], ("20.00", "Awaiting payment"))
        self.assertEqual(got[""], ("20.00", "Awaiting payment"))

    def test_cancelled_registration_can_register_again(self):
        event = self.event(capacity=5)
        self.register(event)
        event.registrations.update(status="Cancelled")
        self.assertEqual(self.register(event).status_code, 201)
        self.assertEqual(event.registrations.count(), 2)

    def test_empty_discount_means_the_ticket_price_and_public_feed_lists_all_three(self):
        event = self.event(title="Gala", status="Published", ticket_price="20.00", member_price="12.00")
        self.register(event, you_are="Student")
        self.assertEqual(str(event.registrations.get().amount), "20.00")
        shown = next(e for e in self.client.get("/api/public/content/").json()["events"] if e["title"] == "Gala")
        self.assertEqual((shown["ticket_price"], shown["member_price"], shown["student_price"]), ("20.00", "12.00", None))

    def test_staff_mark_paid_and_undo(self):
        event = self.event(capacity=5, ticket_price="5.00")
        self.register(event)
        row = event.registrations.get()
        self.client.force_authenticate(self.admin)
        paid = self.client.post(f"/api/admin/registrations/{row.id}/mark-paid/").json()
        self.assertEqual((paid["payment_status"], paid["amount"]), ("Paid", "5.00"))
        self.assertIsNotNone(paid["paid_at"])
        undone = self.client.post(f"/api/admin/registrations/{row.id}/mark-unpaid/").json()
        self.assertEqual((undone["payment_status"], undone["paid_at"]), ("Awaiting payment", None))

    def test_free_registration_cannot_be_marked_paid_and_payment_cannot_be_edited_directly(self):
        free = self.event(capacity=5)
        self.register(free)
        row = free.registrations.get()
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/admin/registrations/{row.id}/mark-paid/").status_code, 400)
        self.client.patch(f"/api/admin/registrations/{row.id}/", {"payment_status": "Paid", "amount": "99"}, format="json")
        row.refresh_from_db()
        self.assertEqual((row.payment_status, row.amount), ("Free", None))

    def test_payment_filter_and_csv_columns(self):
        paid_event = self.event(capacity=5, ticket_price="5.00")
        self.register(paid_event)
        self.register(paid_event, email="e@x.com")
        self.register(self.event(capacity=5, title="Free one"), email="f@x.com")
        first = paid_event.registrations.order_by("id").first()
        self.client.force_authenticate(self.admin)
        self.client.post(f"/api/admin/registrations/{first.id}/mark-paid/")
        listed = self.client.get("/api/admin/registrations/?payment=Paid").json()
        self.assertEqual([r["id"] for r in listed["results"]], [first.id])
        csv = self.client.get("/api/admin/registrations/export/").content.decode()
        self.assertIn("Payment,Amount (USD),Paid at", csv.splitlines()[0])
        self.assertIn(",Paid,5.00,", csv)
        self.assertIn(",Awaiting payment,5.00,,", csv)

    def test_ticket_price_is_set_in_the_event_form_and_cannot_be_negative(self):
        self.client.force_authenticate(self.admin)
        body = {"title": "Gala", "date": str(timezone.localdate() + timedelta(days=30)), "capacity": 40, "status": "Draft"}
        ok = self.client.post("/api/admin/events/", {**body, "ticket_price": "12.50"}, format="json")
        self.assertEqual((ok.status_code, ok.json()["ticket_price"]), (201, "12.50"))
        self.assertEqual(self.client.post("/api/admin/events/", {**body, "ticket_price": "-1"}, format="json").status_code, 400)
