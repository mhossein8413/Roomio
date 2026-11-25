from django.urls import path , include
from . import views

urlpatterns = [
    path("api/v1/" , include("dormitories.api.v1.urls"))
]