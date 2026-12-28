from django.urls import path

from . import services as s

urlpatterns = [path("search_fulltext/search", s.search_view, name="search_fulltext_search"),
               path("search_fulltext/stats", s.stats_view, name="search_fulltext_stats")]
