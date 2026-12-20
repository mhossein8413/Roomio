"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path , include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # API Documentation
    path("api/schema/",SpectacularAPIView.as_view(),name="schema",),

    path("api/docs/",SpectacularSwaggerView.as_view(url_name="schema"),name="swagger-ui",),

    path("api/redoc/",SpectacularRedocView.as_view(url_name="schema"),name="redoc",),

    # Accounts API
    path("accounts/", include("accounts.urls")),

    # Tenants API
    path("tenants/", include("tenants.urls")),

    # Dormitories API
    path("dormitories/", include("dormitories.urls")),

    # Students API
    path("students/", include("students.urls")),

    # Allocations API
    path("allocations/", include("allocations.urls")),

    # Interactions API
    path("interactions/", include("interactions.urls")),

    # Frontend-compatible current-room chat API paths.
    path("api/me/room/chat/", include("chat.compat_urls")),

    path("chat/", include("chat.urls")),
]


if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL , document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL , document_root=settings.MEDIA_ROOT)
