from django.db.models import ProtectedError
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from accounts.permissions import IsSchoolAdminOrReadOnly
from .models import AcademicYear, AcademicTerm, ClassGrade, AcademicClass, Section, Subject, ClassSubject
from .selectors import (
    list_academic_years,
    list_terms_for_year,
    list_class_grades,
    list_academic_classes,
    list_sections_for_class,
    list_subjects,
    list_class_subjects
)
from .serializers import (
    AcademicYearSerializer,
    AcademicTermSerializer,
    ClassGradeSerializer,
    AcademicClassSerializer,
    SectionSerializer,
    SubjectSerializer,
    ClassSubjectSerializer
)
from .services import activate_academic_year, create_academic_year


class AcademicYearViewSet(viewsets.ModelViewSet):
    """
    Manage academic years.
    Provides custom '@action' to atomically activate an academic year.
    """
    queryset = AcademicYear.objects.all().order_by('-start_date')
    serializer_class = AcademicYearSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete this academic year because it contains associated terms or class offerings."},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='activate')
    def activate(self, request, pk=None):
        year = self.get_object()
        activated_year = activate_academic_year(year.id)
        return Response(AcademicYearSerializer(activated_year).data, status=status.HTTP_200_OK)


class AcademicTermViewSet(viewsets.ModelViewSet):
    """
    Manage terms under academic years.
    Filterable by query param: ?academic_year=<id>
    """
    serializer_class = AcademicTermSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        year_id = self.request.query_params.get('academic_year')
        if year_id:
            return list_terms_for_year(year_id)
        return AcademicTerm.objects.all().order_by('academic_year', 'display_order', 'start_date')

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete this term because it is referenced by existing academic records."},
                status=status.HTTP_400_BAD_REQUEST
            )


class ClassGradeViewSet(viewsets.ModelViewSet):
    """
    Manage reusable class/grade definitions.
    Creation requires only 'name'.
    Filterable by query param: ?is_active=true|false
    """
    serializer_class = ClassGradeSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            return list_class_grades(is_active=is_active.lower() == 'true')
        return list_class_grades()

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete this class definition because it is offered in one or more academic years."},
                status=status.HTTP_400_BAD_REQUEST
            )


class AcademicClassViewSet(viewsets.ModelViewSet):
    """
    Manage class offerings in a specific academic year.
    Filterable by query param: ?academic_year=<id>
    """
    serializer_class = AcademicClassSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        year_id = self.request.query_params.get('academic_year')
        return list_academic_classes(academic_year_id=year_id)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete this academic class because it has associated sections or records."},
                status=status.HTTP_400_BAD_REQUEST
            )


class SectionViewSet(viewsets.ModelViewSet):
    """
    Manage sections under academic classes.
    Filterable by query param: ?academic_class=<id>
    """
    serializer_class = SectionSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        class_id = self.request.query_params.get('academic_class')
        if class_id:
            return list_sections_for_class(class_id)
        return Section.objects.all().order_by('academic_class', 'name')

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete this section because it contains student enrolments or academic records."},
                status=status.HTTP_400_BAD_REQUEST
            )


class SubjectViewSet(viewsets.ModelViewSet):
    """
    Manage reusable subject catalogue entries.
    Filterable by query param: ?is_active=true|false, ?search=<term>
    """
    serializer_class = SubjectSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        is_active = self.request.query_params.get('is_active')
        search = self.request.query_params.get('search')
        active_bool = is_active.lower() == 'true' if is_active is not None else None
        return list_subjects(is_active=active_bool, search=search)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {
                    "detail": "Cannot delete this subject because it is allocated to one or more academic classes. You may deactivate it instead."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        subject = self.get_object()
        subject.is_active = not subject.is_active
        subject.save(update_fields=['is_active', 'updated_at'])
        return Response(SubjectSerializer(subject).data, status=status.HTTP_200_OK)


class ClassSubjectViewSet(viewsets.ModelViewSet):
    """
    Manage class-subject allocations for specific academic classes.
    Filterable by query params: ?academic_class=<id>, ?academic_year=<id>, ?subject_type=CORE|ELECTIVE, ?is_active=true|false
    """
    serializer_class = ClassSubjectSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        academic_class_id = self.request.query_params.get('academic_class')
        academic_year_id = self.request.query_params.get('academic_year')
        subject_type = self.request.query_params.get('subject_type')
        is_active = self.request.query_params.get('is_active')
        active_bool = is_active.lower() == 'true' if is_active is not None else None

        return list_class_subjects(
            academic_class_id=academic_class_id,
            academic_year_id=academic_year_id,
            subject_type=subject_type,
            is_active=active_bool
        )

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {
                    "detail": "Cannot delete this class-subject allocation because it is referenced by existing curriculum or academic records."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        allocation = self.get_object()
        allocation.is_active = not allocation.is_active
        allocation.save(update_fields=['is_active', 'updated_at'])
        return Response(ClassSubjectSerializer(allocation).data, status=status.HTTP_200_OK)


