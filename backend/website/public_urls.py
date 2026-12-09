from django.urls import path

from . import public

urlpatterns = [
    # forms
    path("event-registrations/", public.RegisterForEvent.as_view()),
    path("membership-applications/", public.ApplyForMembership.as_view()),
    path("contact-messages/", public.ContactMessageCreate.as_view()),
    path("sponsor-enquiries/", public.SponsorEnquiryCreate.as_view()),
    path("health/", public.Health.as_view()),
    path("public/visit/", public.RecordVisit.as_view()),
    path("public/visit/event/", public.RecordVisitEvent.as_view()),
    # published content
    path("public/content/", public.PublicContent.as_view()),
    path("public/events/", public.PublicEvents.as_view()),
    path("public/projects/", public.PublicProjects.as_view()),
    path("public/news/", public.PublicNews.as_view()),
    path("public/sponsors/", public.PublicSponsors.as_view()),
    path("public/board/", public.PublicBoard.as_view()),
    path("public/president-message/", public.PublicPresidentMessage.as_view()),
    path("public/settings/", public.PublicSettings.as_view()),
]
