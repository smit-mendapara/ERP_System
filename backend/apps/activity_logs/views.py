import csv
from django.http import HttpResponse
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from .models import ActionChoices, ActivityLog, ModuleChoices
from .permissions import IsStrictSchoolAdmin
from .selectors import get_activity_log_by_id, get_activity_logs
from .serializers import ActivityLogDetailSerializer, ActivityLogListSerializer
from .services import log_activity


class StandardActivityLogPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


def sanitize_csv_cell(value) -> str:
    """
    Prevent CSV formula injection by prepending single quote if value begins with dangerous characters.
    """
    if value is None:
        return ""
    val_str = str(value)
    if val_str and val_str[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{val_str}"
    return val_str


class ActivityLogListView(generics.ListAPIView):
    """
    List activity logs with pagination, search, and filtering.
    EXCLUSIVELY ACCESSIBLE TO SCHOOL ADMINISTRATORS.
    """
    permission_classes = [IsStrictSchoolAdmin]
    serializer_class = ActivityLogListSerializer
    pagination_class = StandardActivityLogPagination

    @extend_schema(
        parameters=[
            OpenApiParameter('search', str, description='Search actor name, username, description, entity'),
            OpenApiParameter('module', str, description='Filter by module name'),
            OpenApiParameter('action', str, description='Filter by action type'),
            OpenApiParameter('actor_id', str, description='Filter by actor user ID'),
            OpenApiParameter('entity_type', str, description='Filter by entity type'),
            OpenApiParameter('date_from', str, description='Filter from date (YYYY-MM-DD)'),
            OpenApiParameter('date_to', str, description='Filter to date (YYYY-MM-DD)'),
        ]
    )
    def get_queryset(self):
        params = self.request.query_params
        return get_activity_logs(
            search=params.get('search', ''),
            module=params.get('module', ''),
            action=params.get('action', ''),
            actor_id=params.get('actor_id', ''),
            entity_type=params.get('entity_type', ''),
            date_from=params.get('date_from', ''),
            date_to=params.get('date_to', ''),
        )


class ActivityLogDetailView(generics.RetrieveAPIView):
    """
    Retrieve single activity log entry by UUID.
    EXCLUSIVELY ACCESSIBLE TO SCHOOL ADMINISTRATORS.
    """
    permission_classes = [IsStrictSchoolAdmin]
    serializer_class = ActivityLogDetailSerializer
    queryset = ActivityLog.objects.select_related('actor').all()
    lookup_field = 'pk'


class ActivityLogExportView(APIView):
    """
    Export filtered activity logs to CSV.
    EXCLUSIVELY ACCESSIBLE TO SCHOOL ADMINISTRATORS.
    """
    permission_classes = [IsStrictSchoolAdmin]

    @extend_schema(
        parameters=[
            OpenApiParameter('search', str, description='Search term'),
            OpenApiParameter('module', str, description='Filter by module'),
            OpenApiParameter('action', str, description='Filter by action'),
            OpenApiParameter('actor_id', str, description='Filter by actor user ID'),
            OpenApiParameter('entity_type', str, description='Filter by entity type'),
            OpenApiParameter('date_from', str, description='Filter from date (YYYY-MM-DD)'),
            OpenApiParameter('date_to', str, description='Filter to date (YYYY-MM-DD)'),
        ]
    )
    def get(self, request):
        params = request.query_params
        logs_qs = get_activity_logs(
            search=params.get('search', ''),
            module=params.get('module', ''),
            action=params.get('action', ''),
            actor_id=params.get('actor_id', ''),
            entity_type=params.get('entity_type', ''),
            date_from=params.get('date_from', ''),
            date_to=params.get('date_to', ''),
        )

        # Prepare HTTP streaming response
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="activity_logs.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Timestamp',
            'Actor Name',
            'Actor Username',
            'Action',
            'Module',
            'Entity Type',
            'Entity ID',
            'Entity Description',
            'Description',
            'Changes Summary',
            'IP Address',
        ])

        count = 0
        for log in logs_qs.iterator(chunk_size=500):
            count += 1
            # Summarize changes
            changes_summary = ""
            if log.changes and isinstance(log.changes, dict):
                summary_parts = []
                for field, diff in log.changes.items():
                    if isinstance(diff, dict):
                        old_val = diff.get('old', '')
                        new_val = diff.get('new', '')
                        summary_parts.append(f"{field}: {old_val} -> {new_val}")
                    else:
                        summary_parts.append(f"{field}: {diff}")
                changes_summary = "; ".join(summary_parts)

            writer.writerow([
                sanitize_csv_cell(log.created_at.strftime('%Y-%m-%d %H:%M:%S')),
                sanitize_csv_cell(log.actor_name),
                sanitize_csv_cell(log.actor_username),
                sanitize_csv_cell(log.get_action_display()),
                sanitize_csv_cell(log.get_module_display()),
                sanitize_csv_cell(log.entity_type),
                sanitize_csv_cell(log.entity_id),
                sanitize_csv_cell(log.entity_display),
                sanitize_csv_cell(log.description),
                sanitize_csv_cell(changes_summary),
                sanitize_csv_cell(log.ip_address or ""),
            ])

        # Audit the export action itself without recursion
        applied_filters = {
            k: v for k, v in params.items()
            if k in ['search', 'module', 'action', 'actor_id', 'entity_type', 'date_from', 'date_to'] and v
        }
        log_activity(
            actor=request.user,
            action=ActionChoices.EXPORT,
            module=ModuleChoices.ACTIVITY_LOGS,
            entity_type='ActivityLog',
            entity_display=f"{count} records",
            description=f"Exported {count} activity log records to CSV.",
            metadata={'record_count': count, 'filters': applied_filters},
            request=request,
        )

        return response
