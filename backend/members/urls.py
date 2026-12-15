from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("", views.home, name="members-home"),
    path(
        "media/complaint_photos/<path:photo_path>",
        views.ComplaintPhotoView.as_view(),
        name="complaint-photo",
    ),
    path("api/complaints/", views.ComplaintListCreateView.as_view(), name="complaint-list-create"),
    path("api/complaints/summary/", views.ComplaintSummaryView.as_view(), name="complaint-summary"),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/register/", views.RegistrationView.as_view(), name="register"),
    path("api/me/", views.CurrentUserView.as_view(), name="current-user"),
    path("api/complaints/<int:complaint_id>/status/",views.ComplaintStatusUpdateView.as_view(),
    name="complaint-status-update",),
]
# python manage.py shell -c "from django.contrib.auth import get_user_model; print(list(get_user_model().objects.values_list('username', 'is_active')))"