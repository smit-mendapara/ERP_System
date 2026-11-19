import datetime
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Holiday, HolidayCategory
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity, compute_field_changes


class AttendanceConflictError(Exception):
    def __init__(self, conflict_info, message=""):
        self.conflict_info = conflict_info
        self.message = message
        super().__init__(self.message)


def shift_date_by_years(d, years):
    """Safely shift a calendar date by n years, handling leap years."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        # Feb 29 in a leap year shifting to a non-leap year
        return d.replace(month=2, day=28, year=d.year + years)


DEFAULT_HOLIDAY_CATEGORIES = [
    {
        "name": "National Holiday",
        "code": "NATIONAL",
        "description": "Nationally recognized mandatory public holidays (e.g. Independence Day, Republic Day)."
    },
    {
        "name": "Religious/Festival Holiday",
        "code": "FESTIVAL",
        "description": "Cultural, religious, and festival observances."
    },
    {
        "name": "School Holiday",
        "code": "SCHOOL",
        "description": "Institutional non-instructional days (e.g. Founder's Day, Annual Day off)."
    },
    {
        "name": "Vacation",
        "code": "VACATION",
        "description": "Extended breaks such as Summer, Winter, or Autumn vacation periods."
    },
    {
        "name": "Other",
        "code": "OTHER",
        "description": "Special or miscellaneous declared holidays."
    },
]


def ensure_default_holiday_categories():
    """
    Ensure the sensible initial holiday categories exist in the database.
    """
    categories = []
    for cat_data in DEFAULT_HOLIDAY_CATEGORIES:
        category, _ = HolidayCategory.objects.get_or_create(
            code=cat_data["code"],
            defaults={
                "name": cat_data["name"],
                "description": cat_data["description"],
                "is_active": True
            }
        )
        categories.append(category)
    return categories


def check_attendance_conflicts_for_dates(start_date, end_date):
    """
    Check if any student or staff attendance records exist on dates within the range.
    Preserves records and reports exact counts and affected dates to the administrator.
    """
    from attendance.models import StudentAttendance, StaffAttendance

    student_records = StudentAttendance.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    )
    staff_records = StaffAttendance.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    )

    student_count = student_records.count()
    staff_count = staff_records.count()

    affected_dates_set = set(student_records.values_list('date', flat=True)).union(
        set(staff_records.values_list('date', flat=True))
    )
    affected_dates = sorted([d.isoformat() for d in affected_dates_set])

    has_conflicts = (student_count > 0 or staff_count > 0)

    return {
        "has_conflicts": has_conflicts,
        "student_attendance_count": student_count,
        "staff_attendance_count": staff_count,
        "affected_dates": affected_dates,
    }


@transaction.atomic
def create_holiday(
    *,
    name,
    category_id,
    academic_year_id,
    start_date,
    end_date=None,
    description="",
    is_active=True,
    user=None,
    confirm_attendance_conflict=False
):
    """
    Create a new holiday with cross-academic-year validation, overlap check,
    and attendance conflict verification.
    """
    from academics.models import AcademicYear

    if isinstance(start_date, str):
        start_date = datetime.date.fromisoformat(start_date)
    if end_date is None:
        end_date = start_date
    elif isinstance(end_date, str):
        end_date = datetime.date.fromisoformat(end_date)

    if end_date < start_date:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    try:
        category = HolidayCategory.objects.get(id=category_id)
    except HolidayCategory.DoesNotExist:
        raise ValidationError({"category": "Invalid holiday category."})

    try:
        primary_academic_year = AcademicYear.objects.get(id=academic_year_id)
    except AcademicYear.DoesNotExist:
        raise ValidationError({"academic_year": "Invalid academic year."})

    # Check attendance conflicts on the affected dates
    conflict_info = check_attendance_conflicts_for_dates(start_date, end_date)
    if conflict_info["has_conflicts"] and not confirm_attendance_conflict:
        msg = (
            f"Attendance records already exist on {len(conflict_info['affected_dates'])} date(s) within this holiday range "
            f"({conflict_info['student_attendance_count']} student records, {conflict_info['staff_attendance_count']} staff records). "
            f"Confirm to save the holiday and preserve existing attendance records."
        )
        raise AttendanceConflictError(conflict_info, msg)

    # Cross-Academic-Year Handling:
    # Check if the holiday range spans outside the primary academic year boundaries
    created_holidays = []

    # If the holiday falls completely within primary academic year:
    if start_date >= primary_academic_year.start_date and end_date <= primary_academic_year.end_date:
        holiday = Holiday(
            name=name.strip(),
            category=category,
            academic_year=primary_academic_year,
            start_date=start_date,
            end_date=end_date,
            description=description.strip(),
            is_active=is_active,
            created_by=user,
            updated_by=user
        )
        holiday.full_clean()
        holiday.save()
        created_holidays.append(holiday)
    else:
        # Cross-academic-year boundary holiday:
        # Find all academic years that overlap with [start_date, end_date]
        overlapping_years = AcademicYear.objects.filter(
            start_date__lte=end_date,
            end_date__gte=start_date
        ).order_by('start_date')

        if not overlapping_years.exists():
            # If no overlapping academic years exist, associate with primary
            holiday = Holiday(
                name=name.strip(),
                category=category,
                academic_year=primary_academic_year,
                start_date=start_date,
                end_date=end_date,
                description=description.strip(),
                is_active=is_active,
                created_by=user,
                updated_by=user
            )
            holiday.full_clean()
            holiday.save()
            created_holidays.append(holiday)
        else:
            # Segment the holiday across overlapping academic years
            for year in overlapping_years:
                seg_start = max(start_date, year.start_date)
                seg_end = min(end_date, year.end_date)
                if seg_start <= seg_end:
                    holiday = Holiday(
                        name=name.strip(),
                        category=category,
                        academic_year=year,
                        start_date=seg_start,
                        end_date=seg_end,
                        description=description.strip(),
                        is_active=is_active,
                        created_by=user,
                        updated_by=user
                    )
                    holiday.full_clean()
                    holiday.save()
                    created_holidays.append(holiday)

    for h in created_holidays:
        log_activity(
            actor=user,
            action=ActionChoices.CREATE,
            module=ModuleChoices.HOLIDAYS,
            entity_type='Holiday',
            entity_id=str(h.id),
            entity_display=f"{h.name} ({h.start_date} to {h.end_date})",
            description=f"Created holiday '{h.name}' ({h.start_date} to {h.end_date}).",
            metadata={'category': h.category.name, 'academic_year': str(h.academic_year)}
        )

    return created_holidays[0] if len(created_holidays) == 1 else created_holidays


@transaction.atomic
def update_holiday(
    *,
    holiday_id,
    name=None,
    category_id=None,
    start_date=None,
    end_date=None,
    description=None,
    is_active=None,
    user=None,
    confirm_attendance_conflict=False
):
    """
    Update an existing holiday with overlap validation and attendance conflict detection.
    """
    try:
        holiday = Holiday.objects.select_for_update().get(id=holiday_id)
    except Holiday.DoesNotExist:
        raise ValidationError("Holiday not found.")

    new_start = start_date or holiday.start_date
    if isinstance(new_start, str):
        new_start = datetime.date.fromisoformat(new_start)

    new_end = end_date or holiday.end_date
    if isinstance(new_end, str):
        new_end = datetime.date.fromisoformat(new_end)

    if new_end < new_start:
        raise ValidationError({"end_date": "End date cannot be earlier than start date."})

    if category_id:
        try:
            holiday.category = HolidayCategory.objects.get(id=category_id)
        except HolidayCategory.DoesNotExist:
            raise ValidationError({"category": "Invalid holiday category."})

    if (new_start != holiday.start_date or new_end != holiday.end_date) and (is_active is None or is_active is True):
        conflict_info = check_attendance_conflicts_for_dates(new_start, new_end)
        if conflict_info["has_conflicts"] and not confirm_attendance_conflict:
            msg = (
                f"Attendance records already exist on {len(conflict_info['affected_dates'])} date(s) within the new holiday range "
                f"({conflict_info['student_attendance_count']} student records, {conflict_info['staff_attendance_count']} staff records). "
                f"Confirm to save changes and preserve existing attendance records."
            )
            raise AttendanceConflictError(conflict_info, msg)

    fields_to_track = ['name', 'start_date', 'end_date', 'description', 'is_active']
    old_state = {f: getattr(holiday, f) for f in fields_to_track}

    if name is not None:
        holiday.name = name.strip()
    if description is not None:
        holiday.description = description.strip()
    if is_active is not None:
        holiday.is_active = is_active

    holiday.start_date = new_start
    holiday.end_date = new_end
    holiday.updated_by = user
    holiday.full_clean()
    holiday.save()

    changes = compute_field_changes(old_state, holiday, fields_to_track)
    if changes:
        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.HOLIDAYS,
            entity_type='Holiday',
            entity_id=str(holiday.id),
            entity_display=f"{holiday.name} ({holiday.start_date} to {holiday.end_date})",
            description=f"Updated holiday '{holiday.name}'.",
            changes=changes
        )

    return holiday


def copy_holidays_preview(*, source_year_id, destination_year_id):
    """
    Preview holidays to be copied from a source academic year to a destination academic year.
    Calculates destination dates with year-offset adjustment and checks for potential overlaps.
    """
    from academics.models import AcademicYear

    try:
        source_year = AcademicYear.objects.get(id=source_year_id)
        dest_year = AcademicYear.objects.get(id=destination_year_id)
    except AcademicYear.DoesNotExist:
        raise ValidationError("Invalid source or destination academic year.")

    if source_year.id == dest_year.id:
        raise ValidationError("Source and destination academic years must be different.")

    source_holidays = Holiday.objects.filter(
        academic_year=source_year,
        is_active=True
    ).select_related('category').order_by('start_date')

    # Year offset calculation
    year_offset = dest_year.start_date.year - source_year.start_date.year

    existing_dest_holidays = list(Holiday.objects.filter(
        academic_year=dest_year,
        is_active=True
    ))

    preview_items = []
    for h in source_holidays:
        # Calculate shifted dates
        proposed_start = shift_date_by_years(h.start_date, year_offset)
        proposed_end = shift_date_by_years(h.end_date, year_offset)

        # Check if dates fall within destination academic year
        is_within_dest_year = (proposed_start >= dest_year.start_date and proposed_end <= dest_year.end_date)

        # Check conflicts with existing destination holidays
        conflicts = [
            dh.name for dh in existing_dest_holidays
            if dh.start_date <= proposed_end and dh.end_date >= proposed_start
        ]

        # Check existing attendance on proposed destination dates
        attendance_conflict = check_attendance_conflicts_for_dates(proposed_start, proposed_end)

        preview_items.append({
            "source_id": str(h.id),
            "name": h.name,
            "category_id": str(h.category.id),
            "category_name": h.category.name,
            "category_code": h.category.code,
            "description": h.description,
            "source_start_date": h.start_date.isoformat(),
            "source_end_date": h.end_date.isoformat(),
            "proposed_start_date": proposed_start.isoformat(),
            "proposed_end_date": proposed_end.isoformat(),
            "is_within_dest_year": is_within_dest_year,
            "has_overlap_conflict": len(conflicts) > 0,
            "overlap_conflict_names": conflicts,
            "has_attendance_conflict": attendance_conflict["has_conflicts"],
            "attendance_conflict_count": attendance_conflict["student_attendance_count"] + attendance_conflict["staff_attendance_count"],
        })

    return {
        "source_year_id": str(source_year.id),
        "source_year_name": source_year.name,
        "destination_year_id": str(dest_year.id),
        "destination_year_name": dest_year.name,
        "year_offset": year_offset,
        "total_source_holidays": len(preview_items),
        "holidays": preview_items,
    }


@transaction.atomic
def copy_holidays_confirm(
    *,
    destination_year_id,
    selected_holidays,
    user,
    confirm_attendance_conflicts=False
):
    """
    Atomically copy confirmed holidays to the destination academic year.
    Never modifies source-year records.
    """
    from academics.models import AcademicYear

    try:
        dest_year = AcademicYear.objects.get(id=destination_year_id)
    except AcademicYear.DoesNotExist:
        raise ValidationError("Invalid destination academic year.")

    if not selected_holidays:
        raise ValidationError("No holidays selected for copying.")

    created = []
    for item in selected_holidays:
        name = item.get("name", "").strip()
        category_id = item.get("category_id")
        start_date = item.get("start_date")
        end_date = item.get("end_date") or start_date
        description = item.get("description", "").strip()

        holiday = create_holiday(
            name=name,
            category_id=category_id,
            academic_year_id=dest_year.id,
            start_date=start_date,
            end_date=end_date,
            description=description,
            is_active=True,
            user=user,
            confirm_attendance_conflict=confirm_attendance_conflicts
        )
        created.append(holiday)

    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.HOLIDAYS,
        entity_type='Holiday',
        entity_display=f"Copied {len(created)} holidays to {dest_year.name}",
        description=f"Copied {len(created)} holidays to academic year '{dest_year.name}'.",
        metadata={'destination_year': str(dest_year.id), 'copied_count': len(created)}
    )

    return {
        "destination_year_id": str(dest_year.id),
        "copied_count": len(created),
    }
