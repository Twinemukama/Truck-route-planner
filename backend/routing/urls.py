"""URL patterns for the routing API."""
from django.urls import path

from routing.views import AnalyzeRoutesView


urlpatterns = [
    path(
        "analyze/",
        AnalyzeRoutesView.as_view(),
        name="analyze-routes",
    ),
]