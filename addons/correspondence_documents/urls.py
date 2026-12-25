from django.urls import path

from .views import mail_documents

urlpatterns = [path("correspondence/mails/<uuid:pk>/documents", mail_documents)]
