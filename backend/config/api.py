"""Shared building blocks for the admin API."""
import csv

from django.db.models import Count, ProtectedError, Q
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.response import Response


class AdminViewSet(viewsets.ModelViewSet):
    """
    CRUD plus the two things every list screen needs:
    * ?search= over `search_fields`
    * ?status= filtering, with a count per status returned as "counts" for the filter chips
    """

    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    search_fields = ()
    status_field = "status"
    filter_params = {}  # query parameter -> model lookup

    def base_queryset(self):
        queryset = super().get_queryset()
        for param, lookup in self.filter_params.items():
            value = self.request.query_params.get(param)
            if value:
                if lookup.endswith("id") or lookup.endswith("year"):
                    if not value.isdigit():
                        return queryset.none()
                queryset = queryset.filter(**{lookup: value})
        term = self.request.query_params.get("search", "").strip()
        if term and self.search_fields:
            condition = Q()
            for field in self.search_fields:
                condition |= Q(**{f"{field}__icontains": term})
            queryset = queryset.filter(condition)
        return queryset

    def filter_queryset(self, queryset):
        queryset = self.base_queryset()
        value = self.request.query_params.get("status")
        if value and self.status_field and self.action in ("list", "export"):
            queryset = queryset.filter(**{self.status_field: value})
        return queryset

    def get_object(self):
        # Detail routes must not be narrowed by list filters.
        obj = super().get_queryset().filter(pk=self.kwargs["pk"]).first() if str(self.kwargs.get("pk", "")).isdigit() else None
        if obj is None:
            from django.http import Http404

            raise Http404
        self.check_object_permissions(self.request, obj)
        return obj

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        if self.status_field:
            base = self.base_queryset()
            rows = base.order_by().values(self.status_field).annotate(n=Count("id", distinct=True))
            counts = {str(row[self.status_field]): row["n"] for row in rows}
            counts["All"] = base.count()
            response.data["counts"] = counts
        return response

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "This record is used elsewhere, so it cannot be deleted."},
                status=status.HTTP_409_CONFLICT,
            )


def csv_response(filename, header, rows):
    """CSV download that is safe to open in Excel, with Khmer text intact."""

    def safe(value):
        text = "" if value is None else str(value)
        # stop spreadsheet formula injection from public form input
        return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")
    writer = csv.writer(response)
    writer.writerow(header)
    for row in rows:
        writer.writerow([safe(v) for v in row])
    return response
