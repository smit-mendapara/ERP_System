from django.core.exceptions import ValidationError as DjangoValidationError, PermissionDenied
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsSchoolAdmin,
    IsSchoolAdminOrReadOnly,
    IsAuthenticatedApplicationUser,
)
from academics.models import AcademicYear, AcademicClass, Section
from staff.models import Staff, ClassTeacherAssignment, SubjectTeacherAssignment
from students.models import Student, StudentEnrolment
from .models import PeriodStructure, Period, Room, TimetableEntry
from .serializers import (
    PeriodStructureSerializer,
    PeriodSerializer,
    RoomSerializer,
    TimetableEntrySerializer,
    BulkSaveTimetableSerializer,
    CopyPreviewRequestSerializer,
    CopyConfirmRequestSerializer,
)
from .selectors import (
    get_period_structure_for_class,
    get_section_weekly_timetable,
    get_teacher_weekly_timetable,
    get_student_timetable,
    get_guardian_linked_students,
    get_guardian_child_timetable,
    get_active_working_days,
)
from .services import (
    bulk_save_timetable_entries,
    copy_timetable_preview,
    copy_timetable_confirm,
)


class PeriodStructureViewSet(viewsets.ModelViewSet):
    queryset = PeriodStructure.objects.all().prefetch_related('periods', 'applicable_classes')
    serializer_class = PeriodStructureSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        academic_year_id = self.request.query_params.get('academic_year')
        if academic_year_id:
            qs = qs.filter(academic_year_id=academic_year_id)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() == 'true'))
        return qs


class PeriodViewSet(viewsets.ModelViewSet):
    queryset = Period.objects.all().select_related('period_structure')
    serializer_class = PeriodSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        structure_id = self.request.query_params.get('period_structure')
        if structure_id:
            qs = qs.filter(period_structure_id=structure_id)
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() == 'true'))
        return qs.order_by('period_number')


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=(is_active.lower() == 'true'))
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(name__icontains=search)
        return qs.order_by('name')


class TimetableEntryViewSet(viewsets.ModelViewSet):
    queryset = TimetableEntry.objects.all().select_related(
        'academic_year', 'academic_class', 'section', 'period', 'subject', 'teacher', 'room'
    )
    serializer_class = TimetableEntrySerializer
    permission_classes = [IsSchoolAdminOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class SectionScheduleView(APIView):
    """
    Get full weekly timetable context for a section:
    Periods, working days, current entries, authorized subjects/teachers, and rooms.
    Role-aware:
    - Admin: can view any section
    - Teacher: can view
    - Student: only their enrolled section
    - Parent: only sections of their linked children
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        section_id = request.query_params.get('section_id')
        period_structure_id = request.query_params.get('period_structure_id')
        if not section_id:
            return Response({"error": "section_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        is_admin = user.is_superuser or user.groups.filter(name__in=['School Admin', 'Admin']).exists()

        try:
            section = Section.objects.select_related('academic_class', 'academic_class__academic_year').get(id=section_id)
        except Section.DoesNotExist:
            return Response({"error": "Section not found"}, status=status.HTTP_404_NOT_FOUND)

        # Non-admin role-based permission checks
        if not is_admin:
            # Check student profile
            if hasattr(user, 'student_profile') and user.student_profile:
                enrolled = StudentEnrolment.objects.filter(
                    student=user.student_profile,
                    section=section,
                    status=StudentEnrolment.EnrolmentStatus.ACTIVE
                ).exists()
                if not enrolled:
                    raise PermissionDenied("You can only view the timetable for your enrolled section.")

            # Check guardian profile
            elif hasattr(user, 'guardian_profile') and user.guardian_profile:
                linked_students = get_guardian_linked_students(user.guardian_profile)
                linked_section_ids = StudentEnrolment.objects.filter(
                    student__in=linked_students,
                    status=StudentEnrolment.EnrolmentStatus.ACTIVE
                ).values_list('section_id', flat=True)
                if section.id not in linked_section_ids:
                    raise PermissionDenied("You can only view timetables for sections where your children are enrolled.")

            # Check teacher
            elif hasattr(user, 'staff_profile') and user.staff_profile:
                # Teachers can view timetables (read-only)
                pass
            else:
                raise PermissionDenied("Access denied.")

        data = get_section_weekly_timetable(str(section.id), period_structure_id=period_structure_id)

        # Format response
        structure_data = None
        if data["period_structure"]:
            structure_data = {
                "id": str(data["period_structure"].id),
                "name": data["period_structure"].name,
                "is_default": data["period_structure"].is_default
            }

        available_structures_data = [
            {
                "id": str(ps.id),
                "name": ps.name,
                "is_default": ps.is_default
            }
            for ps in data["available_period_structures"]
        ]

        periods_data = [
            {
                "id": str(p.id),
                "name": p.name,
                "period_number": p.period_number,
                "period_type": p.period_type,
                "period_type_display": p.get_period_type_display(),
                "start_time": p.start_time.strftime('%H:%M'),
                "end_time": p.end_time.strftime('%H:%M')
            }
            for p in data["periods"]
        ]

        entries_data = [
            TimetableEntrySerializer(e).data
            for e in data["entries"]
        ]

        curriculum_data = [
            {
                "id": str(a.id),
                "subject_id": str(a.subject.id),
                "subject_name": a.subject.name,
                "subject_code": a.subject.code,
                "teacher_id": str(a.teacher.id),
                "teacher_name": a.teacher.full_name
            }
            for a in data["curriculum_assignments"]
        ]

        rooms_data = [
            {
                "id": str(r.id),
                "name": r.name,
                "capacity": r.capacity
            }
            for r in data["rooms"]
        ]

        return Response({
            "section": {
                "id": str(section.id),
                "name": section.name,
                "class_id": str(section.academic_class.id),
                "class_name": section.academic_class.class_grade.name,
                "academic_year_id": str(section.academic_class.academic_year.id),
                "academic_year_name": section.academic_class.academic_year.name
            },
            "period_structure": structure_data,
            "available_period_structures": available_structures_data,
            "periods": periods_data,
            "working_days": data["working_days"],
            "entries": entries_data,
            "curriculum_assignments": curriculum_data,
            "rooms": rooms_data
        })


class MyScheduleView(APIView):
    """
    Get personal schedule for the authenticated user:
    - If teacher: returns teaching timetable entries for the active academic year.
    - If student: returns enrolled section timetable.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        academic_year_id = request.query_params.get('academic_year_id')
        academic_year = None
        if academic_year_id:
            academic_year = AcademicYear.objects.filter(id=academic_year_id).first()

        # 1. Teacher schedule
        if hasattr(user, 'staff_profile') and user.staff_profile:
            teacher = user.staff_profile
            data = get_teacher_weekly_timetable(teacher, academic_year)
            entries_data = [
                TimetableEntrySerializer(e).data
                for e in data["entries"]
            ]
            return Response({
                "role": "TEACHER",
                "teacher": {
                    "id": str(teacher.id),
                    "full_name": teacher.full_name,
                    "employee_id": teacher.employee_id
                },
                "academic_year": {
                    "id": str(data["academic_year"].id),
                    "name": data["academic_year"].name
                } if data["academic_year"] else None,
                "working_days": data["working_days"],
                "entries": entries_data
            })

        # 2. Student schedule
        if hasattr(user, 'student_profile') and user.student_profile:
            student = user.student_profile
            data = get_student_timetable(student, academic_year)
            if not data.get("timetable"):
                return Response({
                    "role": "STUDENT",
                    "student": {
                        "id": str(student.id),
                        "full_name": f"{student.first_name} {student.last_name}".strip(),
                        "admission_number": student.admission_number
                    },
                    "timetable": None,
                    "message": "No active enrolment or timetable found."
                })

            t = data["timetable"]
            return Response({
                "role": "STUDENT",
                "student": {
                    "id": str(student.id),
                    "full_name": f"{student.first_name} {student.last_name}".strip(),
                    "admission_number": student.admission_number
                },
                "section": {
                    "id": str(t["section"].id),
                    "name": t["section"].name,
                    "class_name": t["academic_class"].class_grade.name,
                    "year_name": t["academic_year"].name
                },
                "periods": [
                    {
                        "id": str(p.id),
                        "name": p.name,
                        "period_number": p.period_number,
                        "period_type": p.period_type,
                        "start_time": p.start_time.strftime('%H:%M'),
                        "end_time": p.end_time.strftime('%H:%M')
                    }
                    for p in t["periods"]
                ],
                "working_days": t["working_days"],
                "entries": [TimetableEntrySerializer(e).data for e in t["entries"]]
            })

        return Response({"error": "No staff or student profile linked to this user account."}, status=status.HTTP_400_BAD_REQUEST)


class ParentChildrenView(APIView):
    """
    List all children linked to the authenticated parent/guardian.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not hasattr(user, 'guardian_profile') or not user.guardian_profile:
            return Response({"error": "User does not have an active guardian profile."}, status=status.HTTP_403_FORBIDDEN)

        guardian = user.guardian_profile
        linked_students = get_guardian_linked_students(guardian)

        active_year = AcademicYear.objects.filter(is_active=True).first()

        results = []
        for s in linked_students:
            enrolment = StudentEnrolment.objects.filter(
                student=s,
                status=StudentEnrolment.EnrolmentStatus.ACTIVE
            ).select_related('section', 'academic_class', 'academic_class__class_grade').first()

            results.append({
                "student_id": str(s.id),
                "full_name": f"{s.first_name} {s.last_name}".strip(),
                "admission_number": s.admission_number,
                "current_class": enrolment.academic_class.class_grade.name if enrolment else None,
                "current_section": enrolment.section.name if enrolment and enrolment.section else None,
                "section_id": str(enrolment.section.id) if enrolment and enrolment.section else None
            })

        return Response({
            "guardian_name": guardian.full_name,
            "children": results
        })


class ChildScheduleView(APIView):
    """
    Get timetable for a specific linked child of the parent.
    Verifies that the child is legitimately linked to this guardian.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not hasattr(user, 'guardian_profile') or not user.guardian_profile:
            return Response({"error": "User does not have an active guardian profile."}, status=status.HTTP_403_FORBIDDEN)

        student_id = request.query_params.get('student_id')
        if not student_id:
            return Response({"error": "student_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        guardian = user.guardian_profile
        try:
            data = get_guardian_child_timetable(guardian, student_id)
        except PermissionDenied as e:
            return Response({"error": str(e)}, status=status.HTTP_403_FORBIDDEN)

        if not data.get("timetable"):
            return Response({
                "student": {
                    "id": str(data["student"].id),
                    "full_name": f"{data['student'].first_name} {data['student'].last_name}".strip(),
                    "admission_number": data["student"].admission_number
                },
                "timetable": None,
                "message": "No active enrolment or timetable found for this student."
            })

        t = data["timetable"]
        return Response({
            "student": {
                "id": str(data["student"].id),
                "full_name": f"{data['student'].first_name} {data['student'].last_name}".strip(),
                "admission_number": data["student"].admission_number
            },
            "section": {
                "id": str(t["section"].id),
                "name": t["section"].name,
                "class_name": t["academic_class"].class_grade.name,
                "year_name": t["academic_year"].name
            },
            "periods": [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "period_number": p.period_number,
                    "period_type": p.period_type,
                    "start_time": p.start_time.strftime('%H:%M'),
                    "end_time": p.end_time.strftime('%H:%M')
                }
                for p in t["periods"]
            ],
            "working_days": t["working_days"],
            "entries": [TimetableEntrySerializer(e).data for e in t["entries"]]
        })


class BulkSaveTimetableAPIView(APIView):
    """
    Bulk create, update, or clear timetable slots for a section.
    Enforces atomic validation across teacher/room conflicts and subject teacher authorization.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = BulkSaveTimetableSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        section_id = serializer.validated_data['section_id']
        period_structure_id = serializer.validated_data.get('period_structure_id')
        entries_data = serializer.validated_data['entries']

        try:
            saved = bulk_save_timetable_entries(
                section_id=str(section_id),
                entries_data=entries_data,
                period_structure_id=str(period_structure_id) if period_structure_id else None,
                user=request.user
            )
            return Response({
                "message": f"Successfully updated timetable ({len(saved)} slots active).",
                "saved_count": len(saved)
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"error": e.message_dict if hasattr(e, 'message_dict') else str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CopyTimetablePreviewAPIView(APIView):
    """
    Preview copying timetable from a source section to a target section.
    Reports conflicts, missing teachers, and overwrite alerts.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = CopyPreviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        source_section_id = str(serializer.validated_data['source_section_id'])
        target_section_id = str(serializer.validated_data['target_section_id'])
        target_academic_year_id = serializer.validated_data.get('target_academic_year_id')

        try:
            preview = copy_timetable_preview(
                source_section_id=source_section_id,
                target_section_id=target_section_id,
                target_academic_year_id=str(target_academic_year_id) if target_academic_year_id else None
            )
            return Response(preview, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CopyTimetableConfirmAPIView(APIView):
    """
    Confirm and apply selected copy entries to the target section.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = CopyConfirmRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target_section_id = str(serializer.validated_data['target_section_id'])
        selected_items = serializer.validated_data['selected_items']
        overwrite = serializer.validated_data.get('overwrite', False)

        try:
            applied = copy_timetable_confirm(
                target_section_id=target_section_id,
                selected_items=selected_items,
                overwrite=overwrite,
                user=request.user
            )
            return Response({
                "message": f"Successfully copied {len(applied)} timetable entries.",
                "copied_count": len(applied)
            }, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"error": e.message_dict if hasattr(e, 'message_dict') else str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
