from django.urls import path

from . import views

urlpatterns = [
    path("privacy/references", views.ReferenceView.as_view(), name="privacy-references"),
    path("privacy/categories", views.CategorySaveView.as_view(), name="privacy-categories"),
    path("privacy/processings", views.ProcessingListView.as_view(), name="privacy-processings"),
    path("privacy/processings/<uuid:pk>", views.ProcessingView.as_view(), name="privacy-processing"),
    path("privacy/processings/<uuid:pk>/<str:step>", views.ProcessingView.as_view(), name="privacy-processing-step"),
    path("privacy/requests", views.RequestListView.as_view(), name="privacy-requests"),
    path("privacy/requests/<uuid:pk>", views.RequestView.as_view(), name="privacy-request"),
    path("privacy/requests/<uuid:pk>/find", views.RequestFindView.as_view(), name="privacy-request-find"),
    path("privacy/requests/<uuid:pk>/<str:step>", views.RequestView.as_view(), name="privacy-request-step"),
    path("privacy/breaches", views.BreachListView.as_view(), name="privacy-breaches"),
    path("privacy/breaches/<uuid:pk>", views.BreachView.as_view(), name="privacy-breach"),
    path("privacy/breaches/<uuid:pk>/<str:step>", views.BreachView.as_view(), name="privacy-breach-step"),
    path("privacy/reports/<str:code>", views.ReportView.as_view(), name="privacy-report"),
]
