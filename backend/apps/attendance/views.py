import csv
import datetime
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsSchoolAdmin
from .permissions import IsSchoolAdminOrClassTeacher
from .selectors import (
    get_student_attendance_sheet,
    get_staff_attendance_sheet,
    get_student_daily_summary,
    get_student_history_report,
    get_staff_daily_summary,
    get_staff_history_report,
)
from .serializers import (
    StudentAttendanceBulkInputSerializer,
    StudentAttendanceCorrectionInputSerializer,
    StudentAttendanceRecordSerializer,
    StaffAttendanceBulkInputSerializer,
    StaffAttendanceCorrectionInputSerializer,
    StaffAttendanceRecordSerializer,
)
from .services import (
    record_student_attendance_bulk,
    correct_student_attendance,
    record_staff_attendance_bulk,
    correct_staff_attendance,
)


class ClassTeacherSectionsView(APIView):
    """
    Returns sections assigned to the logged-in teacher as class teacher.
    If the user is School Admin, returns is_admin: True.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def get(self, request):
        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        if is_admin:
            return Response({'is_admin': True, 'assignments': []})

        staff = getattr(user, 'staff_profile', None) or getattr(user, 'staff', None)
        if not staff:
            return Response({'is_admin': False, 'assignments': []})

        from staff.models import ClassTeacherAssignment
        assignments = ClassTeacherAssignment.objects.filter(teacher=staff).select_related(
            'section',
            'section__academic_class',
            'section__academic_class__class_grade',
            'academic_year'
        )

        results = [
            {
                'id': str(a.id),
                'academic_year_id': str(a.academic_year_id),
                'academic_year_name': a.academic_year.name if a.academic_year else '',
                'academic_class_id': str(a.section.academic_class_id),
                'class_name': a.section.academic_class.class_grade.name,
                'section_id': str(a.section_id),
                'section_name': a.section.name,
                'label': f"{a.section.academic_class.class_grade.name} - Section {a.section.name}",
            }
            for a in assignments
        ]
        return Response({'is_admin': False, 'assignments': results})


class StudentAttendanceSheetView(APIView):
    """
    Retrieve attendance sheet for a specific section and date.
    Returns enrolled students with current attendance and session status.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def get(self, request):
        academic_year = request.query_params.get('academic_year')
        section = request.query_params.get('section')
        date_str = request.query_params.get('date') or str(timezone.localdate())

        if not academic_year or not section:
            return Response(
                {"detail": "academic_year and section query parameters are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            target_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            sheet_data = get_student_attendance_sheet(
                academic_year_id=academic_year,
                section_id=section,
                attendance_date=target_date
            )
            return Response(sheet_data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response({"detail": e.message_dict if hasattr(e, 'message_dict') else str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StudentAttendanceBulkView(APIView):
    """
    Submit or update attendance for an entire class section.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def post(self, request):
        serializer = StudentAttendanceBulkInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = record_student_attendance_bulk(
                academic_year_id=data['academic_year'],
                academic_class_id=data['academic_class'],
                section_id=data['section'],
                attendance_date=data['date'],
                records=data['records'],
                user=request.user,
                is_override=data.get('is_override', False),
                override_reason=data.get('override_reason', "")
            )
            return Response(result, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response(e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StudentAttendanceCorrectionView(APIView):
    """
    Correct a single student attendance record with audit trail.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def post(self, request, pk):
        serializer = StudentAttendanceCorrectionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            attendance = correct_student_attendance(
                attendance_id=pk,
                new_status=data['status'],
                reason=data['reason'],
                user=request.user
            )
            return Response(StudentAttendanceRecordSerializer(attendance).data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response(e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StudentAttendanceSummaryView(APIView):
    """
    Daily student attendance summary across classes and sections.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def get(self, request):
        academic_year = request.query_params.get('academic_year')
        date_str = request.query_params.get('date') or str(timezone.localdate())
        class_id = request.query_params.get('class') or request.query_params.get('academic_class')
        section_id = request.query_params.get('section')

        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        if not is_admin:
            staff = getattr(user, 'staff_profile', None) or getattr(user, 'staff', None)
            from staff.models import ClassTeacherAssignment
            assigned = list(ClassTeacherAssignment.objects.filter(teacher=staff).values_list('section_id', flat=True)) if staff else []
            if not assigned:
                return Response({"detail": "You are not assigned as a class teacher to any section."}, status=status.HTTP_403_FORBIDDEN)
            if section_id:
                if not any(str(sec) == str(section_id) for sec in assigned):
                    return Response({"detail": "You do not have permission to view attendance summary for this section."}, status=status.HTTP_403_FORBIDDEN)
            else:
                section_id = str(assigned[0])

        if not academic_year:
            return Response({"detail": "academic_year query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            summary = get_student_daily_summary(
                academic_year_id=academic_year,
                date=target_date,
                class_id=class_id,
                section_id=section_id
            )
            return Response(summary, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StudentAttendanceReportView(APIView):
    """
    Date-range student attendance statistics and percentages.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def get(self, request):
        academic_year = request.query_params.get('academic_year')
        class_id = request.query_params.get('class') or request.query_params.get('academic_class')
        section_id = request.query_params.get('section')
        student_id = request.query_params.get('student')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        user = request.user
        is_admin = user.groups.filter(name__in=['School Admin', 'Admin']).exists()
        if not is_admin:
            staff = getattr(user, 'staff_profile', None) or getattr(user, 'staff', None)
            from staff.models import ClassTeacherAssignment
            assigned = list(ClassTeacherAssignment.objects.filter(teacher=staff).values_list('section_id', flat=True)) if staff else []
            if not assigned:
                return Response({"detail": "You are not assigned as a class teacher to any section."}, status=status.HTTP_403_FORBIDDEN)
            if section_id:
                if not any(str(sec) == str(section_id) for sec in assigned):
                    return Response({"detail": "You do not have permission to view attendance reports for this section."}, status=status.HTTP_403_FORBIDDEN)
            else:
                section_id = str(assigned[0])

        try:
            s_date = datetime.date.fromisoformat(start_date) if start_date else None
            e_date = datetime.date.fromisoformat(end_date) if end_date else None
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        report = get_student_history_report(
            academic_year_id=academic_year,
            class_id=class_id,
            section_id=section_id,
            student_id=student_id,
            start_date=s_date,
            end_date=e_date
        )
        return Response(report, status=status.HTTP_200_OK)


class StudentAttendanceExportCSVView(APIView):
    """
    Export student attendance report as a downloadable CSV.
    """
    permission_classes = [IsSchoolAdminOrClassTeacher]

    def get(self, request):
        academic_year = request.query_params.get('academic_year')
        class_id = request.query_params.get('class') or request.query_params.get('academic_class')
        section_id = request.query_params.get('section')
        student_id = request.query_params.get('student')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            s_date = datetime.date.fromisoformat(start_date) if start_date else None
            e_date = datetime.date.fromisoformat(end_date) if end_date else None
        except ValueError:
            return Response({"detail": "Invalid date format."}, status=status.HTTP_400_BAD_REQUEST)

        report = get_student_history_report(
            academic_year_id=academic_year,
            class_id=class_id,
            section_id=section_id,
            student_id=student_id,
            start_date=s_date,
            end_date=e_date
        )

        response = HttpResponse(content_type='text/csv')
        filename = f"student_attendance_{timezone.localdate().isoformat()}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow([
            "Admission Number",
            "Student Name",
            "Class",
            "Section",
            "Total Recorded Days",
            "Present Days",
            "Absent Days",
            "Attendance Percentage (%)"
        ])

        for row in report:
            pct_str = f"{row['attendance_percentage']}%" if row['attendance_percentage'] is not None else "N/A"
            writer.writerow([
                row['admission_number'],
                row['full_name'],
                row['class_name'],
                row['section_name'],
                row['total_recorded_days'],
                row['present_count'],
                row['absent_count'],
                pct_str
            ])

        return response


# ========================================================
# STAFF ATTENDANCE VIEWS
# ========================================================

class StaffAttendanceSheetView(APIView):
    """
    Retrieve attendance sheet for active staff on a given date.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        date_str = request.query_params.get('date') or str(timezone.localdate())
        department_id = request.query_params.get('department')

        try:
            target_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            sheet_data = get_staff_attendance_sheet(
                attendance_date=target_date,
                department_id=department_id
            )
            return Response(sheet_data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffAttendanceBulkView(APIView):
    """
    Bulk submit or update staff attendance.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request):
        serializer = StaffAttendanceBulkInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = record_staff_attendance_bulk(
                attendance_date=data['date'],
                records=data['records'],
                user=request.user,
                is_override=data.get('is_override', False),
                override_reason=data.get('override_reason', "")
            )
            return Response(result, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response(e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffAttendanceCorrectionView(APIView):
    """
    Correct a single staff attendance record with audit trail.
    """
    permission_classes = [IsSchoolAdmin]

    def post(self, request, pk):
        serializer = StaffAttendanceCorrectionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            attendance = correct_staff_attendance(
                attendance_id=pk,
                new_status=data['status'],
                reason=data['reason'],
                user=request.user
            )
            return Response(StaffAttendanceRecordSerializer(attendance).data, status=status.HTTP_200_OK)
        except DjangoValidationError as e:
            return Response(e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffAttendanceSummaryView(APIView):
    """
    Daily staff attendance summary breakdown.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        date_str = request.query_params.get('date') or str(timezone.localdate())
        department_id = request.query_params.get('department')

        try:
            target_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            summary = get_staff_daily_summary(
                date=target_date,
                department_id=department_id
            )
            return Response(summary, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffAttendanceReportView(APIView):
    """
    Date-range staff attendance history and percentage statistics.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        staff_id = request.query_params.get('staff')
        department_id = request.query_params.get('department')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            s_date = datetime.date.fromisoformat(start_date) if start_date else None
            e_date = datetime.date.fromisoformat(end_date) if end_date else None
        except ValueError:
            return Response({"detail": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        report = get_staff_history_report(
            staff_id=staff_id,
            department_id=department_id,
            start_date=s_date,
            end_date=e_date
        )
        return Response(report, status=status.HTTP_200_OK)


class StaffAttendanceExportCSVView(APIView):
    """
    Export staff attendance report as a downloadable CSV.
    """
    permission_classes = [IsSchoolAdmin]

    def get(self, request):
        staff_id = request.query_params.get('staff')
        department_id = request.query_params.get('department')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            s_date = datetime.date.fromisoformat(start_date) if start_date else None
            e_date = datetime.date.fromisoformat(end_date) if end_date else None
        except ValueError:
            return Response({"detail": "Invalid date format."}, status=status.HTTP_400_BAD_REQUEST)

        report = get_staff_history_report(
            staff_id=staff_id,
            department_id=department_id,
            start_date=s_date,
            end_date=e_date
        )

        response = HttpResponse(content_type='text/csv')
        filename = f"staff_attendance_{timezone.localdate().isoformat()}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow([
            "Employee ID",
            "Staff Name",
            "Department",
            "Designation",
            "Total Recorded Days",
            "Present Days",
            "Absent Days",
            "Half Days",
            "On Leave Days",
            "Attendance Percentage (%)"
        ])

        for row in report:
            pct_str = f"{row['attendance_percentage']}%" if row['attendance_percentage'] is not None else "N/A"
            writer.writerow([
                row['employee_id'],
                row['full_name'],
                row['department_name'],
                row['designation_name'],
                row['total_recorded_days'],
                row['present_count'],
                row['absent_count'],
                row['half_day_count'],
                row['on_leave_count'],
                pct_str
            ])

        return response

