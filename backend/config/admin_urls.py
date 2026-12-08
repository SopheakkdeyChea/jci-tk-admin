from django.urls import path
from rest_framework.routers import DefaultRouter

from accounts import views as accounts
from membership import views as membership
from website import views as website

router = DefaultRouter()
router.register("board-years", website.BoardYearViewSet)
router.register("board-members", website.BoardMemberViewSet)
router.register("events", website.EventViewSet)
router.register("event-photos", website.EventPhotoViewSet)
router.register("registrations", website.RegistrationViewSet)
router.register("projects", website.ProjectViewSet)
router.register("news", website.NewsViewSet)
router.register("banners", website.BannerViewSet)
router.register("about-milestones", website.AboutMilestoneViewSet)
router.register("sponsors", website.SponsorViewSet)
router.register("member-stories", website.MemberStoryViewSet)
router.register("contact-messages", website.ContactMessageViewSet)
router.register("sponsor-enquiries", website.SponsorEnquiryViewSet)
router.register("members", membership.MemberViewSet)
router.register("applications", membership.ApplicationViewSet)
router.register("payments", membership.PaymentViewSet)
router.register("users", accounts.UserViewSet)

urlpatterns = [
    path("dashboard/", website.DashboardView.as_view()),
    path("president-message/", website.PresidentMessageView.as_view()),
    path("about/", website.AboutPageView.as_view()),
    path("settings/", website.SettingsView.as_view()),
    path("visitors/", website.VisitorsView.as_view()),
    path("role-permissions/", accounts.RolePermissionView.as_view()),
] + router.urls
