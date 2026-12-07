from django.urls import path

from .views import BlockCreateView


urlpatterns = [
    path(
        "organizations/<int:organization_id>/blocks/",BlockCreateView.as_view(),name="block-create",),
]