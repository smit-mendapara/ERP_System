from typing import List, Dict, Any, Optional
from django.db import transaction
from django.core.exceptions import ValidationError

from academics.models import AcademicYear, AcademicClass, Section, Subject
from staff.models import Staff, SubjectTeacherAssignment
from school_settings.models import WorkingDay
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from .models import PeriodStructure, Period, Room, TimetableEntry, DayOfWeekChoices
from .selectors import get_period_structure_for_class


def validate_timetable_slot_conflicts(
    academic_year: AcademicYear,
    day_of_week: int,
    period: Period,
    teacher: Staff,
    room: Optional[Room] = None,
    exclude_entry_id: Optional[str] = None
) -> None:
    """
    Validate teacher and room conflicts for a proposed timetable slot.
    """
    # Teacher conflict check
    teacher_conflict = TimetableEntry.objects.filter(
        academic_year=academic_year,
        day_of_week=day_of_week,
        period=period,
        teacher=teacher
    )
    if exclude_entry_id:
        teacher_conflict = teacher_conflict.exclude(id=exclude_entry_id)

    if teacher_conflict.exists():
        c = teacher_conflict.first()
        day_label = DayOfWeekChoices(day_of_week).label
        raise ValidationError({
            "teacher": f"Teacher '{teacher.full_name}' is already assigned to {c.academic_class.class_grade.name}-{c.section.name} during {period.name} on {day_label}."
        })

    # Room conflict check
    if room:
        room_conflict = TimetableEntry.objects.filter(
            academic_year=academic_year,
            day_of_week=day_of_week,
            period=period,
            room=room
        )
        if exclude_entry_id:
            room_conflict = room_conflict.exclude(id=exclude_entry_id)

        if room_conflict.exists():
            c = room_conflict.first()
            day_label = DayOfWeekChoices(day_of_week).label
            raise ValidationError({
                "room": f"Room '{room.name}' is already booked for {c.academic_class.class_grade.name}-{c.section.name} during {period.name} on {day_label}."
            })


@transaction.atomic
def bulk_save_timetable_entries(
    section_id: str,
    entries_data: List[Dict[str, Any]],
    period_structure_id: Optional[str] = None,
    user: Optional[Any] = None
) -> List[TimetableEntry]:
    """
    Atomically update/save timetable entries for a section.
    Replaces existing entries for the specified day_of_week and period slots,
    or clears entries if subject/teacher is empty.
    Optionally binds the class to the selected period_structure.
    """
    section = Section.objects.select_related('academic_class', 'academic_class__academic_year').get(id=section_id)
    academic_class = section.academic_class
    academic_year = academic_class.academic_year

    if period_structure_id:
        chosen_structure = PeriodStructure.objects.filter(
            id=period_structure_id,
            academic_year=academic_year
        ).first()
        if chosen_structure:
            if chosen_structure.is_default:
                # Remove from other custom structures for this year so default applies
                other_structures = PeriodStructure.objects.filter(
                    academic_year=academic_year,
                    applicable_classes=academic_class
                )
                for os in other_structures:
                    os.applicable_classes.remove(academic_class)
            else:
                chosen_structure.applicable_classes.add(academic_class)
                other_structures = PeriodStructure.objects.filter(
                    academic_year=academic_year,
                    applicable_classes=academic_class
                ).exclude(id=chosen_structure.id)
                for os in other_structures:
                    os.applicable_classes.remove(academic_class)

    saved_entries = []

    for item in entries_data:
        day_of_week = int(item['day_of_week'])
        period_id = item['period_id']
        period = Period.objects.get(id=period_id)
        subject_id = item.get('subject_id')
        teacher_id = item.get('teacher_id')
        room_id = item.get('room_id')
        remarks = item.get('remarks', '')

        # Existing entry for this slot
        existing_entry = TimetableEntry.objects.filter(
            section=section,
            day_of_week=day_of_week,
            period=period
        ).first()

        # If subject is omitted or None, treat as clearing the slot
        if not subject_id or not teacher_id:
            if existing_entry:
                existing_entry.delete()
            continue

        subject = Subject.objects.get(id=subject_id)
        teacher = Staff.objects.get(id=teacher_id)
        room = Room.objects.get(id=room_id) if room_id else None

        if existing_entry:
            existing_entry.academic_year = academic_year
            existing_entry.academic_class = academic_class
            existing_entry.subject = subject
            existing_entry.teacher = teacher
            existing_entry.room = room
            existing_entry.remarks = remarks
            existing_entry.updated_by = user
            existing_entry.full_clean()
            existing_entry.save()
            saved_entries.append(existing_entry)
        else:
            new_entry = TimetableEntry(
                academic_year=academic_year,
                academic_class=academic_class,
                section=section,
                day_of_week=day_of_week,
                period=period,
                subject=subject,
                teacher=teacher,
                room=room,
                remarks=remarks,
                created_by=user,
                updated_by=user
            )
            new_entry.full_clean()
            new_entry.save()
            saved_entries.append(new_entry)

    class_name = academic_class.class_grade.name if hasattr(academic_class, 'class_grade') else str(academic_class)
    log_activity(
        actor=user,
        action=ActionChoices.ASSIGN,
        module=ModuleChoices.TIMETABLES,
        entity_type='TimetableEntry',
        entity_display=f"{class_name} - {section.name}",
        description=f"Saved timetable entries for {class_name} - {section.name} ({len(saved_entries)} active slot(s)).",
        metadata={
            'section_id': str(section.id),
            'academic_class_id': str(academic_class.id),
            'academic_year_id': str(academic_year.id),
            'entries_count': len(saved_entries)
        }
    )

    return saved_entries


def copy_timetable_preview(
    source_section_id: str,
    target_section_id: str,
    target_academic_year_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Preview copying timetable from source_section to target_section:
    - Analyzes each slot in source timetable.
    - Resolves whether target section offers the same subject.
    - Finds designated teacher for target section.
    - Evaluates period compatibility and checks for teacher/room conflicts.
    - Identifies if target slot is already occupied (overwrite required).
    """
    source_section = Section.objects.select_related(
        'academic_class', 'academic_class__class_grade', 'academic_class__academic_year'
    ).get(id=source_section_id)

    target_section = Section.objects.select_related(
        'academic_class', 'academic_class__class_grade', 'academic_class__academic_year'
    ).get(id=target_section_id)

    target_year = target_section.academic_class.academic_year
    target_structure = get_period_structure_for_class(target_section.academic_class)

    source_entries = TimetableEntry.objects.filter(
        section=source_section
    ).select_related('period', 'subject', 'teacher', 'room').order_by('day_of_week', 'period__period_number')

    target_assignments = SubjectTeacherAssignment.objects.filter(
        section=target_section,
        academic_year=target_year,
        teacher__is_active=True,
        teacher__employment_status=Staff.EmploymentStatus.ACTIVE
    ).select_related('subject', 'teacher')

    # Map subject_id -> assigned teacher
    subject_teacher_map = {
        str(a.subject_id): a.teacher
        for a in target_assignments
    }

    # Map period_number -> target period
    target_period_map = {}
    if target_structure:
        for p in target_structure.periods.filter(is_active=True):
            target_period_map[p.period_number] = p

    preview_items = []

    for entry in source_entries:
        source_p_num = entry.period.period_number
        target_period = target_period_map.get(source_p_num)

        item = {
            "source_entry_id": str(entry.id),
            "day_of_week": entry.day_of_week,
            "day_name": DayOfWeekChoices(entry.day_of_week).label,
            "period_number": source_p_num,
            "source_period_name": entry.period.name,
            "subject_id": str(entry.subject.id),
            "subject_name": entry.subject.name,
            "subject_code": entry.subject.code,
            "source_teacher_name": entry.teacher.full_name,
            "target_period_id": str(target_period.id) if target_period else None,
            "target_period_name": target_period.name if target_period else None,
            "target_teacher_id": None,
            "target_teacher_name": None,
            "target_room_id": str(entry.room.id) if entry.room else None,
            "target_room_name": entry.room.name if entry.room else None,
            "status": "VALID",
            "message": "Ready to copy",
            "can_copy": True
        }

        # 1. Period compatibility
        if not target_period:
            item["status"] = "PERIOD_MISMATCH"
            item["message"] = f"Period #{source_p_num} not found in target period structure."
            item["can_copy"] = False
            preview_items.append(item)
            continue

        if target_period.period_type != Period.PeriodType.TEACHING:
            item["status"] = "PERIOD_MISMATCH"
            item["message"] = f"Target period #{source_p_num} is a non-teaching slot ({target_period.get_period_type_display()})."
            item["can_copy"] = False
            preview_items.append(item)
            continue

        # 2. Subject teacher in target section
        target_teacher = subject_teacher_map.get(str(entry.subject_id))
        if not target_teacher:
            item["status"] = "NO_ASSIGNED_TEACHER"
            item["message"] = f"No teacher assigned to teach '{entry.subject.name}' in {target_section.academic_class.class_grade.name}-{target_section.name}."
            item["can_copy"] = False
            preview_items.append(item)
            continue

        item["target_teacher_id"] = str(target_teacher.id)
        item["target_teacher_name"] = target_teacher.full_name

        # 3. Teacher conflict in target year/day/period
        teacher_conflict = TimetableEntry.objects.filter(
            academic_year=target_year,
            day_of_week=entry.day_of_week,
            period=target_period,
            teacher=target_teacher
        ).exclude(section=target_section).first()

        if teacher_conflict:
            item["status"] = "TEACHER_CONFLICT"
            item["message"] = f"Teacher '{target_teacher.full_name}' is already teaching {teacher_conflict.academic_class.class_grade.name}-{teacher_conflict.section.name} during this slot."
            item["can_copy"] = False
            preview_items.append(item)
            continue

        # 4. Room conflict in target year/day/period
        if entry.room:
            room_conflict = TimetableEntry.objects.filter(
                academic_year=target_year,
                day_of_week=entry.day_of_week,
                period=target_period,
                room=entry.room
            ).exclude(section=target_section).first()
            if room_conflict:
                item["status"] = "ROOM_CONFLICT"
                item["message"] = f"Room '{entry.room.name}' is already booked for {room_conflict.academic_class.class_grade.name}-{room_conflict.section.name} during this slot."
                # Room can be cleared or flagged
                item["target_room_id"] = None
                item["target_room_name"] = None

        # 5. Existing entry in target slot
        target_existing = TimetableEntry.objects.filter(
            section=target_section,
            day_of_week=entry.day_of_week,
            period=target_period
        ).first()

        if target_existing:
            item["status"] = "OVERWRITE"
            item["message"] = f"Slot currently occupied by {target_existing.subject.code} ({target_existing.teacher.full_name}). Overwrite required."

        preview_items.append(item)

    return {
        "source_section": {
            "id": str(source_section.id),
            "name": source_section.name,
            "class_name": source_section.academic_class.class_grade.name,
            "year_name": source_section.academic_class.academic_year.name
        },
        "target_section": {
            "id": str(target_section.id),
            "name": target_section.name,
            "class_name": target_section.academic_class.class_grade.name,
            "year_name": target_year.name
        },
        "preview_items": preview_items,
        "total_source_entries": len(source_entries),
        "valid_count": sum(1 for i in preview_items if i["can_copy"]),
        "conflict_count": sum(1 for i in preview_items if not i["can_copy"])
    }


@transaction.atomic
def copy_timetable_confirm(
    target_section_id: str,
    selected_items: List[Dict[str, Any]],
    overwrite: bool = False,
    user: Optional[Any] = None
) -> List[TimetableEntry]:
    """
    Atomically apply confirmed copy items to target_section.
    """
    target_section = Section.objects.select_related(
        'academic_class', 'academic_class__academic_year'
    ).get(id=target_section_id)

    target_year = target_section.academic_class.academic_year
    target_class = target_section.academic_class

    created_entries = []

    for item in selected_items:
        day_of_week = int(item['day_of_week'])
        target_period_id = item['target_period_id']
        subject_id = item['subject_id']
        target_teacher_id = item['target_teacher_id']
        target_room_id = item.get('target_room_id')

        period = Period.objects.get(id=target_period_id)
        subject = Subject.objects.get(id=subject_id)
        teacher = Staff.objects.get(id=target_teacher_id)
        room = Room.objects.get(id=target_room_id) if target_room_id else None

        existing_entry = TimetableEntry.objects.filter(
            section=target_section,
            day_of_week=day_of_week,
            period=period
        ).first()

        if existing_entry:
            if not overwrite:
                continue
            existing_entry.subject = subject
            existing_entry.teacher = teacher
            existing_entry.room = room
            existing_entry.updated_by = user
            existing_entry.full_clean()
            existing_entry.save()
            created_entries.append(existing_entry)
        else:
            entry = TimetableEntry(
                academic_year=target_year,
                academic_class=target_class,
                section=target_section,
                day_of_week=day_of_week,
                period=period,
                subject=subject,
                teacher=teacher,
                room=room,
                created_by=user,
                updated_by=user
            )
            entry.full_clean()
            entry.save()
            created_entries.append(entry)

    target_class_name = target_class.class_grade.name if hasattr(target_class, 'class_grade') else str(target_class)
    log_activity(
        actor=user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.TIMETABLES,
        entity_type='TimetableEntry',
        entity_display=f"{target_class_name} - {target_section.name}",
        description=f"Copied {len(created_entries)} timetable entries to {target_class_name} - {target_section.name}.",
        metadata={
            'target_section_id': str(target_section.id),
            'copied_count': len(created_entries)
        }
    )

    return created_entries

