from django.urls import path

from .views import StudentCreateView

urlpatterns = [
    path(
        "organizations/<int:organization_id>/students/",StudentCreateView.as_view(),name="student-create",),
]