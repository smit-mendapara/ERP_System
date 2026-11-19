from typing import Optional, List, Dict, Any
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch

from academics.models import AcademicYear, AcademicClass, Section
from school_settings.models import WorkingDay
from staff.models import Staff, SubjectTeacherAssignment, ClassTeacherAssignment
from students.models import Student, StudentEnrolment
from parents.models import Guardian, StudentGuardian
from .models import PeriodStructure, Period, Room, TimetableEntry, DayOfWeekChoices


def get_period_structure_for_class(academic_class: AcademicClass) -> Optional[PeriodStructure]:
    """
    Resolve the applicable PeriodStructure for an AcademicClass:
    1. Direct class mapping via applicable_classes.
    2. Fallback to default period structure for the class's academic year.
    """
    custom_structure = PeriodStructure.objects.filter(
        academic_year=academic_class.academic_year,
        applicable_classes=academic_class,
        is_active=True
    ).prefetch_related('periods').first()

    if custom_structure:
        return custom_structure

    return PeriodStructure.objects.filter(
        academic_year=academic_class.academic_year,
        is_default=True,
        is_active=True
    ).prefetch_related('periods').first()


def get_active_working_days() -> List[Dict[str, Any]]:
    """Return configured working days (0=Monday..6=Sunday) that are active."""
    working_days = WorkingDay.objects.filter(is_working_day=True).order_by('day')
    return [
        {
            "day": wd.day,
            "name": wd.get_day_display(),
            "short_name": wd.get_day_display()[:3]
        }
        for wd in working_days
    ]


def get_section_weekly_timetable(
    section_id: str,
    academic_year_id: Optional[str] = None,
    period_structure_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieve full weekly timetable context for a section:
    - Section and class details
    - Applicable period structure and periods
    - Configured school working days
    - Existing timetable entries
    - Authorized subjects and teachers for this section
    - Available active rooms
    - Available period structures for the academic year
    """
    section = Section.objects.select_related(
        'academic_class', 'academic_class__class_grade', 'academic_class__academic_year'
    ).get(id=section_id)

    academic_year = section.academic_class.academic_year

    if period_structure_id:
        period_structure = PeriodStructure.objects.filter(
            id=period_structure_id,
            academic_year=academic_year,
            is_active=True
        ).prefetch_related('periods').first()
    else:
        period_structure = get_period_structure_for_class(section.academic_class)

    periods = []
    if period_structure:
        periods = list(period_structure.periods.filter(is_active=True).order_by('period_number'))

    working_days = get_active_working_days()

    # Get entries
    entries = TimetableEntry.objects.filter(
        section=section,
        academic_year=academic_year
    ).select_related('period', 'subject', 'teacher', 'room')

    # Get authorized subjects and teachers for this section
    curriculum_assignments = SubjectTeacherAssignment.objects.filter(
        section=section,
        academic_year=academic_year,
        teacher__is_active=True,
        teacher__employment_status=Staff.EmploymentStatus.ACTIVE
    ).select_related('subject', 'teacher')

    rooms = Room.objects.filter(is_active=True).order_by('name')

    available_period_structures = PeriodStructure.objects.filter(
        academic_year=academic_year,
        is_active=True
    ).order_by('-is_default', 'name')

    return {
        "section": section,
        "academic_class": section.academic_class,
        "academic_year": academic_year,
        "period_structure": period_structure,
        "available_period_structures": list(available_period_structures),
        "periods": periods,
        "working_days": working_days,
        "entries": list(entries),
        "curriculum_assignments": list(curriculum_assignments),
        "rooms": list(rooms)
    }


def get_teacher_weekly_timetable(teacher: Staff, academic_year: Optional[AcademicYear] = None) -> Dict[str, Any]:
    """
    Retrieve all timetable entries assigned to a teacher for a specific academic year (or active year).
    """
    if not academic_year:
        academic_year = AcademicYear.objects.filter(is_active=True).first()

    if not academic_year:
        return {"teacher": teacher, "academic_year": None, "working_days": [], "entries": []}

    working_days = get_active_working_days()

    entries = TimetableEntry.objects.filter(
        teacher=teacher,
        academic_year=academic_year
    ).select_related(
        'period', 'period__period_structure',
        'academic_class__class_grade', 'section', 'subject', 'room'
    ).order_by('day_of_week', 'period__start_time')

    return {
        "teacher": teacher,
        "academic_year": academic_year,
        "working_days": working_days,
        "entries": list(entries)
    }


def get_student_timetable(student: Student, academic_year: Optional[AcademicYear] = None) -> Dict[str, Any]:
    """
    Retrieve weekly timetable for an enrolled student.
    Strictly verifies student's active enrolment.
    """
    if not academic_year:
        academic_year = AcademicYear.objects.filter(is_active=True).first()

    if not academic_year:
        return {"student": student, "enrolment": None, "timetable": None}

    enrolment = StudentEnrolment.objects.filter(
        student=student,
        academic_year=academic_year,
        status=StudentEnrolment.EnrolmentStatus.ACTIVE
    ).select_related('section', 'academic_class', 'academic_class__class_grade').first()

    if not enrolment or not enrolment.section:
        return {
            "student": student,
            "academic_year": academic_year,
            "enrolment": enrolment,
            "timetable": None
        }

    timetable_data = get_section_weekly_timetable(str(enrolment.section.id))
    return {
        "student": student,
        "academic_year": academic_year,
        "enrolment": enrolment,
        "timetable": timetable_data
    }


def get_guardian_linked_students(guardian: Guardian) -> List[Student]:
    """
    Find all active students linked to this guardian via StudentGuardian or shared Family.
    """
    # 1. Direct StudentGuardian links
    direct_student_ids = StudentGuardian.objects.filter(
        guardian=guardian
    ).values_list('student_id', flat=True)

    # 2. Family links
    family_student_ids = Student.objects.filter(
        family=guardian.family,
        status=Student.StatusChoices.ACTIVE
    ).values_list('id', flat=True)

    all_student_ids = set(direct_student_ids) | set(family_student_ids)

    return list(Student.objects.filter(
        id__in=all_student_ids,
        status=Student.StatusChoices.ACTIVE
    ).order_by('first_name', 'last_name'))


def get_guardian_child_timetable(guardian: Guardian, student_id: str, academic_year: Optional[AcademicYear] = None) -> Dict[str, Any]:
    """
    Retrieve timetable for a linked child of a guardian.
    Rejects any student_id not linked to the guardian.
    """
    linked_students = get_guardian_linked_students(guardian)
    linked_ids = [str(s.id) for s in linked_students]

    if str(student_id) not in linked_ids:
        raise PermissionDenied("You do not have permission to view timetable for this student.")

    student = next(s for s in linked_students if str(s.id) == str(student_id))
    return get_student_timetable(student, academic_year)
