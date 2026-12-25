"""GET/POST /api/v1/correspondence/mails/{id}/documents — thin view over the add-on service."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from modules.archives.api.serializers import DocumentSerializer
from modules.archives.selectors import checklist, visible_documents
from modules.correspondence.selectors import visible_mails

from .services import SOURCE, attach_to_mail


class AttachSerializer(serializers.Serializer):
    node_id = serializers.IntegerField()
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    file = serializers.FileField(required=False, allow_empty_file=True)


@extend_schema(request={"multipart/form-data": AttachSerializer}, responses={201: DocumentSerializer})
@api_view(["GET", "POST"])
@parser_classes([MultiPartParser])
def mail_documents(request, pk):
    mail = get_object_or_404(visible_mails(request.user), pk=pk)
    if request.method == "POST":
        s = AttachSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        doc = attach_to_mail(mail=mail, actor=request.user, upload=s.validated_data.get("file"),
                             node_id=s.validated_data["node_id"], title=s.validated_data["title"])
        return Response(DocumentSerializer(doc, context={"request": request}).data, status=status.HTTP_201_CREATED)
    docs = visible_documents(request.user).filter(source_type=SOURCE, source_id=str(mail.id))
    return Response({
        "configured": checklist(mail.entity_id, check_storage=False).complete,
        "documents": DocumentSerializer(docs, many=True, context={"request": request}).data,
    })
