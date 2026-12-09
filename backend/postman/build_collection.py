"""Rebuilds the Postman collection: python postman/build_collection.py"""
import json
from pathlib import Path


def request(name, method, path, body=None, auth=True, form=None):
    item = {"name": name, "request": {"method": method, "header": [], "url": "{{base_url}}" + path}}
    if not auth:
        item["request"]["auth"] = {"type": "noauth"}
    if body is not None:
        item["request"]["header"].append({"key": "Content-Type", "value": "application/json"})
        item["request"]["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2, ensure_ascii=False)}
    if form:
        item["request"]["body"] = {"mode": "formdata", "formdata": [
            {"key": k, "type": "file", "src": []} if v is None else {"key": k, "type": "text", "value": v} for k, v in form.items()]}
    return item


def crud(base, id_var, sample, listing="", patch=None):
    return [
        request("List", "GET", f"{base}{listing}"),
        request("Get one", "GET", f"{base}{{{{{id_var}}}}}/"),
        request("Create", "POST", base, sample),
        request("Update", "PATCH", f"{base}{{{{{id_var}}}}}/", patch or sample),
        request("Delete", "DELETE", f"{base}{{{{{id_var}}}}}/"),
    ]


A = "/api/admin/"
login = request("Login", "POST", "/api/auth/login/", {"email": "{{email}}", "password": "{{password}}"}, auth=False)
login["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": [
    "const data = pm.response.json();",
    "if (data.access) { pm.collectionVariables.set('access', data.access); pm.collectionVariables.set('refresh', data.refresh); }",
]}}]
consent = {"consent": "on"}

folders = {
    "Auth": [
        login,
        request("Refresh token", "POST", "/api/auth/refresh/", {"refresh": "{{refresh}}"}, auth=False),
        request("Me", "GET", "/api/auth/me/"),
        request("Set password (invitation)", "POST", "/api/auth/set-password/", {"uid": "", "token": "", "password": ""}, auth=False),
    ],
    "Dashboard": [request("Dashboard", "GET", A + "dashboard/")],
    "President message": [
        request("Get", "GET", A + "president-message/?year=2026"),
        request("Publish", "PATCH", A + "president-message/?year=2026", {"action": "publish", "head_en": "Headline", "body_en": "Message"}),
        request("Save draft", "PATCH", A + "president-message/?year=2026", {"action": "draft"}),
    ],
    "Board": [
        request("List years", "GET", A + "board-years/"),
        request("Add next year", "POST", A + "board-years/", {}),
        request("Delete empty year", "DELETE", A + "board-years/{{board_year_id}}/"),
    ] + crud(A + "board-members/", "board_member_id", {"year": 2026, "name": "Name", "role": "Director", "group": "Directors"}, "?year=2026")
    + [request("Upload photo", "PATCH", A + "board-members/{{board_member_id}}/", form={"photo": None})],
    "Events": crud(A + "events/", "event_id", {"title": "New event", "date": "2027-06-01", "time": "08:30", "capacity": 30, "map_url": "https://maps.app.goo.gl/...", "status": "Draft"}, "?status=Published&search="),
    "Event photos": [
        request("List one event's album", "GET", A + "event-photos/?event={{event_id}}&page_size=50"),
        request("Add a photo (form-data, image is a file)", "POST", A + "event-photos/", form={"event": "{{event_id}}", "image": None}),
        request("Delete a photo", "DELETE", A + "event-photos/{{event_photo_id}}/"),
    ],
    "Registrations": [
        request("List", "GET", A + "registrations/?event={{event_id}}&status=Pending"),
        request("Change status", "PATCH", A + "registrations/{{registration_id}}/", {"status": "Confirmed"}),
        request("Export CSV", "GET", A + "registrations/export/"),
    ],
    "Registration payments": [
        request("List paid", "GET", A + "registrations/?payment=Paid"),
        request("List awaiting payment", "GET", A + "registrations/?payment=Awaiting payment"),
        request("Mark paid (cash or bank transfer)", "POST", A + "registrations/{{registration_id}}/mark-paid/"),
        request("Undo paid", "POST", A + "registrations/{{registration_id}}/mark-unpaid/"),
    ],
    "Projects": crud(A + "projects/", "project_id", {"title": "New project", "area": "Community Impact", "status": "Planned"}),
    "News": crud(A + "news/", "news_id", {"title": "Headline", "date": "2026-12-06", "status": "Draft"}),
    "Member stories": crud(A + "member-stories/", "member_story_id", {"name": "Member name", "detail": "Member since 2024 · Business", "quote": "A short quote.", "shown": True})
    + [request("Upload photo", "PATCH", A + "member-stories/{{member_story_id}}/", form={"photo": None})],
    "Sponsors": crud(A + "sponsors/", "sponsor_id", {"name": "Company", "tier": "In-Kind Sponsor", "shown": False}),
    "Contact messages": [
        request("List", "GET", A + "contact-messages/"),
        request("Mark replied", "POST", A + "contact-messages/{{contact_message_id}}/replied/"),
        request("Mark new", "POST", A + "contact-messages/{{contact_message_id}}/mark-new/"),
        request("Delete", "DELETE", A + "contact-messages/{{contact_message_id}}/"),
    ],
    "Sponsor enquiries": [
        request("List", "GET", A + "sponsor-enquiries/"),
        request("Mark contacted", "POST", A + "sponsor-enquiries/{{enquiry_id}}/contacted/"),
        request("Add as sponsor", "POST", A + "sponsor-enquiries/{{enquiry_id}}/convert/"),
        request("Decline", "POST", A + "sponsor-enquiries/{{enquiry_id}}/decline/"),
        request("Delete", "DELETE", A + "sponsor-enquiries/{{enquiry_id}}/"),
    ],
    "Members": crud(A + "members/", "member_id", {"name": "Name", "phone": "012 000 000", "status": "Active"}, "?status=Active&search=")
    + [request("Export CSV", "GET", A + "members/export/")],
    "Applications": [
        request("List", "GET", A + "applications/?status=New"),
        request("Get one", "GET", A + "applications/{{application_id}}/"),
        request("Approve", "POST", A + "applications/{{application_id}}/approve/"),
        request("Invite to interview", "POST", A + "applications/{{application_id}}/interview/"),
        request("Reject", "POST", A + "applications/{{application_id}}/reject/"),
        request("Delete", "DELETE", A + "applications/{{application_id}}/"),
    ],
    "Payments": crud(A + "payments/", "payment_id", {"member": 1, "kind": "Membership fee", "amount": "40", "method": "KHQR", "date": "2026-12-06", "status": "Pending"}, "?status=Pending")
    + [
        request("Mark paid", "POST", A + "payments/{{payment_id}}/mark-paid/"),
        request("Member options", "GET", A + "payments/member-options/"),
        request("Default fee", "GET", A + "payments/defaults/"),
        request("Export CSV", "GET", A + "payments/export/"),
    ],
    "Users and roles": [
        request("List users", "GET", A + "users/"),
        request("Invite user", "POST", A + "users/", {"name": "Name", "email": "person@example.com", "role": "Editor"}),
        request("Update user", "PATCH", A + "users/{{user_id}}/", {"role": "Treasurer"}),
        request("New password link", "POST", A + "users/{{user_id}}/invite/"),
        request("Delete user", "DELETE", A + "users/{{user_id}}/"),
        request("Role permissions", "GET", A + "role-permissions/"),
        request("Change permission", "PATCH", A + "role-permissions/", {"role": "Editor", "area": "payments", "allowed": False}),
    ],
    "Settings": [
        request("Get", "GET", A + "settings/"),
        request("Update", "PATCH", A + "settings/", {"membership_fee": "40", "student_discount_percent": 50, "stat_members": 80}),
    ],
    "Public website forms": [
        request("Event registration", "POST", "/api/event-registrations/", {
            "event_title": "Public Speaking Workshop", "full_name": "Name", "phone_number": "012 000 000",
            "email": "person@example.com", "company_or_school": "", "you_are": "Guest", "notes_or_special": "", **consent}, auth=False),
        request("Membership application", "POST", "/api/membership-applications/", {
            "full_name": "Name", "name_in_khmer": "", "date_of_birth": "2000-01-01", "phone_number": "012 000 000",
            "email": "person@example.com", "you_are": "Student", "school_or_company": "University name", "area_that_interests": "Community Impact", "why_do_you": "", **consent}, auth=False),
        request("Contact message", "POST", "/api/contact-messages/", {
            "name": "Name", "email": "person@example.com", "phone_number": "", "message": "Hello, I would like to know more.", **consent}, auth=False),
        request("Sponsor enquiry (form-data, logo is a file)", "POST", "/api/sponsor-enquiries/", form={
            "company_or_organisation": "Company", "contact_person": "Name", "position": "", "phone_number": "012 000 000",
            "email": "person@example.com", "type_of_support": "Main Sponsor", "message": "", "consent": "on", "logo": None}, auth=False),
    ],
    "Health check": [
        request("Server is up (does not touch the database)", "GET", "/api/health/", auth=False),
        request("Server and database are up", "GET", "/api/health/?db=1", auth=False),
    ],
    "Public website content": [
        request(name, "GET", f"/api/public/{path}/", auth=False)
        for name, path in [("Everything for the website", "content"), ("Events", "events"), ("Projects", "projects"), ("News", "news"), ("Sponsors", "sponsors"),
                           ("Board", "board"), ("President message", "president-message"), ("Settings", "settings")]
    ],
}

variables = {"base_url": "http://localhost:8000", "email": "", "password": "", "access": "", "refresh": ""}
for name in ["board_year", "board_member", "event", "registration", "project", "news", "sponsor", "enquiry", "contact_message", "member", "application", "payment", "user"]:
    variables[name + "_id"] = "1"

collection = {
    "info": {"name": "JCI Toul Kork Admin API", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{access}}", "type": "string"}]},
    "variable": [{"key": k, "value": v} for k, v in variables.items()],
    "item": [{"name": name, "item": items} for name, items in folders.items()],
}
target = Path(__file__).with_name("JCI-ToulKork-Admin.postman_collection.json")
target.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(target.name, len(folders), "folders")
