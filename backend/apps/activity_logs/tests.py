import datetime
import decimal
import uuid
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.test import RequestFactory
from rest_framework import status
from rest_framework.test import APIClient

from activity_logs.models import ActionChoices, ActivityLog, ModuleChoices
from activity_logs.services import compute_field_changes, log_activity

User = get_user_model()


@pytest.fixture
def school_admin_user(db):
    user = User.objects.create_user(
        username='school_admin_test',
        password='password123',
        first_name='Admin',
        last_name='User',
        is_staff=False,
        is_superuser=False
    )
    group, _ = Group.objects.get_or_create(name='School Admin')
    user.groups.add(group)
    return user


@pytest.fixture
def principal_user(db):
    user = User.objects.create_user(
        username='principal_test',
        password='password123',
        first_name='Principal',
        last_name='User',
        is_staff=False,
        is_superuser=False
    )
    group, _ = Group.objects.get_or_create(name='Principal')
    user.groups.add(group)
    return user


@pytest.fixture
def teacher_user(db):
    user = User.objects.create_user(
        username='teacher_test',
        password='password123',
        first_name='Teacher',
        last_name='User',
        is_staff=False,
        is_superuser=False
    )
    group, _ = Group.objects.get_or_create(name='Teacher')
    user.groups.add(group)
    return user


@pytest.fixture
def staff_user(db):
    user = User.objects.create_user(
        username='staff_test',
        password='password123',
        first_name='Staff',
        last_name='User',
        is_staff=False,
        is_superuser=False
    )
    group, _ = Group.objects.get_or_create(name='Staff')
    user.groups.add(group)
    return user


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser(
        username='super_admin_test',
        password='password123',
        email='super@school.edu'
    )


# ==============================================================================
# SECTION A: Model & Service Tests (1 to 10)
# ==============================================================================

@pytest.mark.django_db
def test_activity_log_creation(school_admin_user):
    """1. Activity log creation."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        entity_type='Student',
        entity_id='12345',
        entity_display='John Doe (ADM-001)',
        description='Enrolled new student John Doe.',
        metadata={'gender': 'Male'}
    )
    assert log.id is not None
    assert log.actor == school_admin_user
    assert log.actor_name == 'Admin User'
    assert log.actor_username == 'school_admin_test'
    assert log.action == ActionChoices.CREATE
    assert log.module == ModuleChoices.STUDENTS


@pytest.mark.django_db
def test_actor_snapshot_preservation(school_admin_user):
    """2. Actor snapshot preservation."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        description='Updated settings'
    )
    assert log.actor_name == 'Admin User'
    assert log.actor_username == 'school_admin_test'


@pytest.mark.django_db
def test_anonymous_and_system_events():
    """3. Anonymous/system-generated events."""
    log = log_activity(
        actor=None,
        action=ActionChoices.LOGIN_FAILED,
        module=ModuleChoices.AUTH,
        description='Failed login attempt for unknown user.'
    )
    assert log.actor is None
    assert log.actor_name == 'System'
    assert log.actor_username == 'system'


@pytest.mark.django_db
def test_correct_before_after_change_serialization():
    """4. Correct before/after change serialization."""
    old_state = {'status': 'ACTIVE', 'mobile_number': '1111111111', 'email': 'same@school.edu'}
    new_state = {'status': 'INACTIVE', 'mobile_number': '2222222222', 'email': 'same@school.edu'}
    diff = compute_field_changes(old_state, new_state, ['status', 'mobile_number', 'email'])

    assert 'status' in diff
    assert diff['status'] == {'old': 'ACTIVE', 'new': 'INACTIVE'}
    assert 'mobile_number' in diff
    assert diff['mobile_number'] == {'old': '1111111111', 'new': '2222222222'}
    assert 'email' not in diff  # Unchanged fields must be omitted


@pytest.mark.django_db
def test_sensitive_field_redaction():
    """5. Sensitive field redaction (passwords, tokens, keys)."""
    old_state = {'password': 'old_plain_password', 'name': 'Old Name'}
    new_state = {'password': 'new_plain_password', 'name': 'New Name'}
    diff = compute_field_changes(old_state, new_state, ['password', 'name'])

    assert diff['password'] == {'old': '[REDACTED]', 'new': '[REDACTED]'}
    assert diff['name'] == {'old': 'Old Name', 'new': 'New Name'}

    # Direct log with sensitive metadata
    log = log_activity(
        action=ActionChoices.OTHER,
        module=ModuleChoices.AUTH,
        metadata={'token': 'secret_raw_token_xyz', 'sessionid': 'abcdef123', 'safe': 'normal'}
    )
    assert log.metadata['token'] == '[REDACTED]'
    assert log.metadata['sessionid'] == '[REDACTED]'
    assert log.metadata['safe'] == 'normal'


@pytest.mark.django_db
def test_complex_types_safe_serialization():
    """6. UUID, date, decimal and related-object serialization."""
    test_uuid = uuid.uuid4()
    test_date = datetime.date(2026, 11, 18)
    test_dec = decimal.Decimal('150.50')

    log = log_activity(
        action=ActionChoices.UPDATE,
        module=ModuleChoices.SETTINGS,
        metadata={'uuid': test_uuid, 'date': test_date, 'amount': test_dec}
    )
    assert log.metadata['uuid'] == str(test_uuid)
    assert log.metadata['date'] == '2026-11-18'
    assert log.metadata['amount'] == '150.50'


@pytest.mark.django_db
def test_activity_logs_remain_after_affected_entity_deletion(school_admin_user):
    """7. Activity logs remain after affected entity deletion."""
    from academics.models import ClassGrade
    grade = ClassGrade.objects.create(name='Grade 12')
    grade_id = str(grade.id)

    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.ACADEMICS,
        entity_type='ClassGrade',
        entity_id=grade_id,
        entity_display='Grade 12'
    )
    log_id = log.id

    grade.delete()

    persisted_log = ActivityLog.objects.get(id=log_id)
    assert persisted_log.entity_id == grade_id
    assert persisted_log.entity_display == 'Grade 12'


@pytest.mark.django_db
def test_activity_logs_remain_after_actor_deletion():
    """8. Activity logs remain after actor deletion."""
    actor = User.objects.create_user(username='temporary_actor', password='pw')
    actor_id = actor.id

    log = log_activity(
        actor=actor,
        action=ActionChoices.UPDATE,
        module=ModuleChoices.STUDENTS,
        description='Action by temporary actor'
    )
    log_id = log.id

    actor.delete()

    persisted_log = ActivityLog.objects.get(id=log_id)
    assert persisted_log.actor is None
    assert persisted_log.actor_username == 'temporary_actor'


@pytest.mark.django_db
def test_existing_activity_logs_cannot_be_modified(school_admin_user):
    """9. Existing activity logs cannot be modified through application-level operations."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.SETTINGS,
        description='Immutable original message'
    )

    log.description = 'Tampered description'
    with pytest.raises(PermissionDenied):
        log.save()

    # Bulk update prevention
    with pytest.raises(PermissionDenied):
        ActivityLog.objects.filter(id=log.id).update(description='Tampered bulk')


@pytest.mark.django_db
def test_existing_activity_logs_cannot_be_deleted(school_admin_user):
    """10. Existing activity logs cannot be deleted through application-level operations."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.SETTINGS,
        description='Audit trail'
    )

    with pytest.raises(PermissionDenied):
        log.delete()

    with pytest.raises(PermissionDenied):
        ActivityLog.objects.filter(id=log.id).delete()


# ==============================================================================
# SECTION B: Integration Tests (11 to 21)
# ==============================================================================

@pytest.mark.django_db
def test_student_creation_generates_activity(school_admin_user):
    """11. Student creation generates the correct activity."""
    from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
    from students.services import create_student_with_enrolment

    year = AcademicYear.objects.create(
        name='2026-2027',
        start_date=datetime.date(2026, 4, 1),
        end_date=datetime.date(2027, 3, 31)
    )
    grade = ClassGrade.objects.create(name='Class 1')
    ac_class = AcademicClass.objects.create(academic_year=year, class_grade=grade)
    section = Section.objects.create(academic_class=ac_class, name='A')

    student, _ = create_student_with_enrolment(
        student_data={
            'first_name': 'Aarav',
            'last_name': 'Patel',
            'date_of_birth': datetime.date(2018, 5, 10),
            'gender': 'MALE'
        },
        enrolment_data={
            'academic_year': year,
            'academic_class': ac_class,
            'section': section
        }
    )

    log = ActivityLog.objects.filter(module=ModuleChoices.STUDENTS, action=ActionChoices.CREATE, entity_id=str(student.id)).first()
    assert log is not None
    assert 'Aarav' in log.description


@pytest.mark.django_db
def test_student_update_records_only_changed_fields(school_admin_user):
    """12. Student update records only changed fields."""
    from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
    from students.services import create_student_with_enrolment, update_student

    year = AcademicYear.objects.create(name='2026-2027', start_date=datetime.date(2026, 4, 1), end_date=datetime.date(2027, 3, 31))
    grade = ClassGrade.objects.create(name='Class 2')
    ac_class = AcademicClass.objects.create(academic_year=year, class_grade=grade)
    section = Section.objects.create(academic_class=ac_class, name='B')

    student, _ = create_student_with_enrolment(
        student_data={'first_name': 'Riya', 'last_name': 'Sharma', 'date_of_birth': datetime.date(2017, 3, 15), 'gender': 'FEMALE', 'city': 'Pune'},
        enrolment_data={'academic_year': year, 'academic_class': ac_class, 'section': section}
    )

    update_student(student.id, city='Mumbai')

    log = ActivityLog.objects.filter(module=ModuleChoices.STUDENTS, action=ActionChoices.UPDATE, entity_id=str(student.id)).first()
    assert log is not None
    assert 'city' in log.changes
    assert log.changes['city'] == {'old': 'Pune', 'new': 'Mumbai'}
    assert 'first_name' not in log.changes


@pytest.mark.django_db
def test_attendance_correction_records_previous_and_new_statuses(school_admin_user):
    """13. Attendance correction records previous and new statuses."""
    from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
    from students.services import create_student_with_enrolment
    from attendance.models import StudentAttendance
    from attendance.services import correct_student_attendance

    year = AcademicYear.objects.create(name='2026-2027', start_date=datetime.date(2026, 4, 1), end_date=datetime.date(2027, 3, 31))
    grade = ClassGrade.objects.create(name='Class 3')
    ac_class = AcademicClass.objects.create(academic_year=year, class_grade=grade)
    section = Section.objects.create(academic_class=ac_class, name='C')

    _, enrolment = create_student_with_enrolment(
        student_data={'first_name': 'Diya', 'last_name': 'Joshi', 'date_of_birth': datetime.date(2016, 2, 1), 'gender': 'FEMALE'},
        enrolment_data={'academic_year': year, 'academic_class': ac_class, 'section': section}
    )

    att = StudentAttendance.objects.create(
        student=enrolment.student,
        academic_year=year,
        academic_class=ac_class,
        section=section,
        date=datetime.date(2026, 5, 1),
        status=StudentAttendance.StatusChoices.ABSENT
    )

    correct_student_attendance(
        attendance_id=att.id,
        new_status=StudentAttendance.StatusChoices.PRESENT,
        reason='Bus was late, student attended',
        user=school_admin_user
    )

    log = ActivityLog.objects.filter(module=ModuleChoices.ATTENDANCE, action=ActionChoices.UPDATE, entity_id=str(att.id)).first()
    assert log is not None
    assert log.changes['status'] == {'old': 'ABSENT', 'new': 'PRESENT'}
    assert log.metadata['reason'] == 'Bus was late, student attended'


@pytest.mark.django_db
def test_leave_approval_and_rejection_generate_events(school_admin_user, teacher_user):
    """14. Leave approval and rejection generate appropriate events."""
    from academics.models import AcademicYear
    from staff.models import StaffCategory, Staff
    from leaves.models import LeaveType
    from leaves.services import create_leave_application, approve_leave_application, reject_leave_application

    year = AcademicYear.objects.create(name='2026-2027', start_date=datetime.date(2026, 4, 1), end_date=datetime.date(2027, 3, 31), is_active=True)
    cat = StaffCategory.objects.create(name='Teacher', code='TCH', is_teaching=True)
    staff = Staff.objects.create(
        user=teacher_user,
        category=cat,
        full_name='Sunita Deshmukh',
        employee_id='EMP9901',
        mobile_number='9876543210',
        email='sunita@school.edu',
        joining_date=datetime.date(2025, 6, 1)
    )
    lt = LeaveType.objects.create(name='Casual Leave', code='CL', is_paid=False)

    app1 = create_leave_application(
        staff=staff,
        leave_type=lt,
        academic_year=year,
        start_date=datetime.date(2026, 12, 10),
        end_date=datetime.date(2026, 12, 10),
        reason='Personal work'
    )
    approve_leave_application(app1.id, decided_by=school_admin_user, remarks='Approved')

    log_app = ActivityLog.objects.filter(module=ModuleChoices.LEAVES, action=ActionChoices.APPROVE, entity_id=str(app1.id)).first()
    assert log_app is not None
    assert log_app.actor == school_admin_user

    app2 = create_leave_application(
        staff=staff,
        leave_type=lt,
        academic_year=year,
        start_date=datetime.date(2026, 12, 15),
        end_date=datetime.date(2026, 12, 15),
        reason='Family trip'
    )
    reject_leave_application(app2.id, decided_by=school_admin_user, remarks='Exam day')

    log_rej = ActivityLog.objects.filter(module=ModuleChoices.LEAVES, action=ActionChoices.REJECT, entity_id=str(app2.id)).first()
    assert log_rej is not None


@pytest.mark.django_db
def test_timetable_bulk_save_creates_summary_event(school_admin_user):
    """15. Timetable bulk save creates a meaningful summary event."""
    from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
    from timetables.models import PeriodStructure, Period
    from timetables.services import bulk_save_timetable_entries

    year = AcademicYear.objects.create(name='2026-2027', start_date=datetime.date(2026, 4, 1), end_date=datetime.date(2027, 3, 31))
    grade = ClassGrade.objects.create(name='Class 5')
    ac_class = AcademicClass.objects.create(academic_year=year, class_grade=grade)
    section = Section.objects.create(academic_class=ac_class, name='A')

    ps = PeriodStructure.objects.create(name='Standard 8 Period', academic_year=year, is_default=True)
    p1 = Period.objects.create(period_structure=ps, period_number=1, start_time='08:00', end_time='08:45')

    bulk_save_timetable_entries(
        section_id=str(section.id),
        entries_data=[],
        period_structure_id=str(ps.id),
        user=school_admin_user
    )

    log = ActivityLog.objects.filter(module=ModuleChoices.TIMETABLES, action=ActionChoices.ASSIGN).first()
    assert log is not None
    assert 'Saved timetable entries' in log.description


@pytest.mark.django_db
def test_school_settings_changes_generate_activity_records(school_admin_user):
    """16. School settings changes generate activity records."""
    from school_settings.services import update_school_profile

    update_school_profile({'name': 'Greenwood High School'})

    log = ActivityLog.objects.filter(module=ModuleChoices.SETTINGS, action=ActionChoices.UPDATE).first()
    assert log is not None
    assert 'Greenwood High School' in log.description


@pytest.mark.django_db
def test_auth_login_logout_and_failed_login():
    """17, 18, 19. Successful login, failed login (no password stored), and logout."""
    client = APIClient()

    # 18. Failed login
    res_fail = client.post('/api/v1/auth/login/', {'username': 'nonexistent', 'password': 'super_secret_password_123'})
    assert res_fail.status_code == status.HTTP_401_UNAUTHORIZED

    failed_log = ActivityLog.objects.filter(action=ActionChoices.LOGIN_FAILED).latest('created_at')
    assert failed_log is not None
    # Verify password was NEVER recorded anywhere
    assert 'super_secret_password_123' not in str(failed_log.metadata)
    assert 'super_secret_password_123' not in str(failed_log.changes)
    assert 'super_secret_password_123' not in failed_log.description

    # 17. Successful login
    test_user = User.objects.create_user(username='login_tester', password='correct_password')
    group, _ = Group.objects.get_or_create(name='Teacher')
    test_user.groups.add(group)

    res_login = client.post('/api/v1/auth/login/', {'username': 'login_tester', 'password': 'correct_password'})
    assert res_login.status_code == status.HTTP_200_OK

    success_log = ActivityLog.objects.filter(action=ActionChoices.LOGIN, actor=test_user).first()
    assert success_log is not None

    # 19. Logout
    res_logout = client.post('/api/v1/auth/logout/')
    assert res_logout.status_code == status.HTTP_200_OK

    logout_log = ActivityLog.objects.filter(action=ActionChoices.LOGOUT, actor=test_user).first()
    assert logout_log is not None


@pytest.mark.django_db
def test_rolled_back_transactions_do_not_leave_records():
    """20. Rolled-back business transactions do not leave misleading success records."""
    initial_count = ActivityLog.objects.count()

    try:
        with transaction.atomic():
            log_activity(
                action=ActionChoices.CREATE,
                module=ModuleChoices.STUDENTS,
                description='This will be rolled back'
            )
            # Simulate a database integrity or validation failure
            raise ValueError("Intentional business failure inside atomic transaction")
    except ValueError:
        pass

    assert ActivityLog.objects.count() == initial_count


# ==============================================================================
# SECTION C: Strict Permissions Tests (22 to 35)
# ==============================================================================

@pytest.mark.django_db
def test_school_admin_can_access_activity_logs(school_admin_user):
    """22, 23, 24, 25. School Admin can list, filter, inspect details, and export."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        description='Test audit log entry'
    )

    client = APIClient()
    client.force_login(school_admin_user)

    # 22. List
    res_list = client.get('/api/v1/activity-logs/')
    assert res_list.status_code == status.HTTP_200_OK
    assert res_list.data['count'] >= 1

    # 23. Filter
    res_filter = client.get('/api/v1/activity-logs/?module=STUDENTS')
    assert res_filter.status_code == status.HTTP_200_OK

    # 24. Detail
    res_detail = client.get(f'/api/v1/activity-logs/{log.id}/')
    assert res_detail.status_code == status.HTTP_200_OK
    assert res_detail.data['id'] == str(log.id)

    # 25. Export
    res_export = client.get('/api/v1/activity-logs/export/')
    assert res_export.status_code == status.HTTP_200_OK
    assert res_export['Content-Type'] == 'text/csv; charset=utf-8'


@pytest.mark.django_db
@pytest.mark.parametrize("unauthorized_user_fixture", [
    'principal_user',
    'teacher_user',
    'staff_user',
    'superuser',
])
def test_unauthorized_roles_strictly_denied(request, unauthorized_user_fixture, school_admin_user):
    """26 to 34. Principal, Teachers, Staff, Super Admin are strictly denied (HTTP 403)."""
    user = request.getfixturevalue(unauthorized_user_fixture)

    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        description='Confidential entry'
    )

    client = APIClient()
    client.force_login(user)

    assert client.get('/api/v1/activity-logs/').status_code == status.HTTP_403_FORBIDDEN
    assert client.get(f'/api/v1/activity-logs/{log.id}/').status_code == status.HTTP_403_FORBIDDEN
    assert client.get('/api/v1/activity-logs/export/').status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_unauthenticated_user_denied():
    """33. Unauthenticated users cannot access Activity Logs."""
    client = APIClient()
    assert client.get('/api/v1/activity-logs/').status_code == status.HTTP_403_FORBIDDEN
    assert client.get('/api/v1/activity-logs/export/').status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_unauthorized_user_cannot_guess_uuid(teacher_user, school_admin_user):
    """35. Unauthorized users cannot access records by guessing UUIDs."""
    log = log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        description='Hidden entry'
    )

    client = APIClient()
    client.force_login(teacher_user)
    res = client.get(f'/api/v1/activity-logs/{log.id}/')
    assert res.status_code == status.HTTP_403_FORBIDDEN


# ==============================================================================
# SECTION D: CSV Export Tests (36 to 40)
# ==============================================================================

@pytest.mark.django_db
def test_csv_export_features(school_admin_user):
    """36, 37, 38, 39, 40. Filter, columns, formula injection prevention, recursion prevention."""
    # 38. Create entry with dangerous formula character
    log_activity(
        actor=school_admin_user,
        action=ActionChoices.CREATE,
        module=ModuleChoices.STUDENTS,
        entity_display='=cmd|/c calc!A0',
        description='+100 bonus points'
    )

    client = APIClient()
    client.force_login(school_admin_user)

    # 36 & 37. Export with filters
    res = client.get('/api/v1/activity-logs/export/?module=STUDENTS')
    assert res.status_code == status.HTTP_200_OK

    csv_content = res.content.decode('utf-8')
    lines = csv_content.strip().splitlines()

    # 37. Expected columns in header
    assert 'Timestamp,Actor Name,Actor Username,Action,Module' in lines[0]

    # 38. Formula injection prevented (prepended single quote)
    assert "'=cmd|/c calc!A0" in csv_content
    assert "'+100 bonus points" in csv_content

    # 40. Export action itself was audited without recursion
    export_logs = ActivityLog.objects.filter(action=ActionChoices.EXPORT)
    assert export_logs.count() == 1
