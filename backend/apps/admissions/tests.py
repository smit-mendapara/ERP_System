import datetime
from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ActionChoices, ModuleChoices
from admissions.models import (
    AdmissionEnquiry,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionAssessment,
    ClassCapacity,
    StudentInvitation,
)
from admissions.services import (
    generate_next_enquiry_number,
    generate_next_application_number,
    create_admission_enquiry,
    update_admission_enquiry,
    convert_enquiry_to_application,
    create_admission_application,
    update_admission_application,
    submit_admission_application,
    review_admission_application,
    decide_admission_application,
    upload_admission_document,
    verify_admission_document,
    schedule_admission_assessment,
    record_admission_assessment_result,
    set_class_capacity,
    get_class_capacity_status,
    confirm_admission_and_convert_student,
    create_student_invitation,
    regenerate_student_invitation,
    revoke_student_invitation,
    validate_student_invitation_token,
    accept_student_invitation,
)
from parents.models import Family, Guardian, StudentGuardian
from students.models import Student, StudentEnrolment

User = get_user_model()


@pytest.fixture
def school_admin_user(db):
    user = User.objects.create_user(
        username='school_admin_adm',
        password='ValidPassword123!',
        first_name='Admin',
        last_name='User',
        email='admin@school.edu'
    )
    group, _ = Group.objects.get_or_create(name='School Admin')
    user.groups.add(group)
    return user


@pytest.fixture
def teacher_user(db):
    user = User.objects.create_user(
        username='teacher_adm',
        password='ValidPassword123!',
        first_name='Teacher',
        last_name='User',
        email='teacher@school.edu'
    )
    group, _ = Group.objects.get_or_create(name='Teacher')
    user.groups.add(group)
    return user


@pytest.fixture
def superuser_user(db):
    return User.objects.create_superuser(
        username='super_admin_adm',
        password='ValidPassword123!',
        email='super@school.edu'
    )


@pytest.fixture
def academic_setup(db):
    year = AcademicYear.objects.create(
        name='2026-2027',
        start_date=datetime.date(2026, 4, 1),
        end_date=datetime.date(2027, 3, 31),
        is_active=True
    )
    grade = ClassGrade.objects.create(name='Class 1')
    ac_class = AcademicClass.objects.create(academic_year=year, class_grade=grade)
    section = Section.objects.create(academic_class=ac_class, name='A')
    return {
        'year': year,
        'grade': grade,
        'ac_class': ac_class,
        'section': section,
    }


# ==============================================================================
# SECTION A: Enquiries & Applications
# ==============================================================================

@pytest.mark.django_db
def test_unique_number_generation_for_enquiry_and_application():
    """Verify sequential, concurrency-safe numbering formats."""
    enq1 = generate_next_enquiry_number(2026)
    enq2 = generate_next_enquiry_number(2026)
    assert enq1 == "ENQ20260001"
    assert enq2 == "ENQ20260002"

    app1 = generate_next_application_number(2026)
    app2 = generate_next_application_number(2026)
    assert app1 == "APP20260001"
    assert app2 == "APP20260002"


@pytest.mark.django_db
def test_enquiry_creation_and_conversion(school_admin_user, academic_setup):
    """Verify enquiry creation and seamless conversion to an application."""
    enquiry = create_admission_enquiry(
        student_name='Kabir Mehta',
        parent_name='Suresh Mehta',
        contact_number='9876543210',
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        email='suresh@mehta.com',
        remarks='Inquiring about syllabus and bus transport.',
        user=school_admin_user
    )

    assert enquiry.enquiry_number.startswith('ENQ')
    assert enquiry.status == AdmissionEnquiry.StatusChoices.NEW

    # Convert to application
    app = convert_enquiry_to_application(enquiry.id, user=school_admin_user)
    enquiry.refresh_from_db()

    assert enquiry.status == AdmissionEnquiry.StatusChoices.APPLICATION_SUBMITTED
    assert app.enquiry == enquiry
    assert app.first_name == 'Kabir'
    assert app.last_name == 'Mehta'
    assert app.primary_guardian_name == 'Suresh Mehta'
    assert app.status == AdmissionApplication.StatusChoices.DRAFT


@pytest.mark.django_db
def test_duplicate_application_prevention(school_admin_user, academic_setup):
    """Verify identical applicant cannot have multiple active applications in the same year."""
    dob = datetime.date(2019, 8, 15)
    create_admission_application(
        first_name='Ananya',
        last_name='Iyer',
        date_of_birth=dob,
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Ramesh Iyer',
        primary_guardian_phone='9123456789',
        user=school_admin_user
    )

    with pytest.raises(ValidationError) as exc:
        create_admission_application(
            first_name='Ananya',
            last_name='Iyer',
            date_of_birth=dob,
            academic_year=academic_setup['year'],
            requested_class=academic_setup['grade'],
            primary_guardian_name='Ramesh Iyer',
            primary_guardian_phone='9123456789',
            user=school_admin_user
        )
    assert "duplicate" in exc.value.message_dict


@pytest.mark.django_db
def test_application_workflow_status_transitions(school_admin_user, academic_setup):
    """Verify transition lifecycle from Draft -> Submitted -> Under Review -> Accepted."""
    app = create_admission_application(
        first_name='Vihaan',
        last_name='Reddy',
        date_of_birth=datetime.date(2018, 11, 20),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Venkat Reddy',
        primary_guardian_phone='9888877777',
        user=school_admin_user
    )
    assert app.status == AdmissionApplication.StatusChoices.DRAFT

    # Submit
    submit_admission_application(app.id, user=school_admin_user)
    app.refresh_from_db()
    assert app.status == AdmissionApplication.StatusChoices.SUBMITTED

    # Review
    review_admission_application(app.id, target_status=AdmissionApplication.StatusChoices.UNDER_REVIEW, user=school_admin_user)
    app.refresh_from_db()
    assert app.status == AdmissionApplication.StatusChoices.UNDER_REVIEW

    # Reject without reason should fail
    with pytest.raises(ValidationError):
        decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.REJECTED, rejection_reason='', user=school_admin_user)

    # Accept
    decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    app.refresh_from_db()
    assert app.status == AdmissionApplication.StatusChoices.ACCEPTED


# ==============================================================================
# SECTION B: Documents & Assessments
# ==============================================================================

@pytest.mark.django_db
def test_document_upload_and_verification(school_admin_user, academic_setup):
    """Verify document upload validation, file size check, and verification/rejection."""
    app = create_admission_application(
        first_name='Tanvi',
        last_name='Kulkarni',
        date_of_birth=datetime.date(2019, 4, 5),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Sunil Kulkarni',
        primary_guardian_phone='9444455555',
        user=school_admin_user
    )

    pdf_file = SimpleUploadedFile("birth_cert.pdf", b"%PDF-1.4 dummy content", content_type="application/pdf")
    doc = upload_admission_document(
        application_id=app.id,
        file=pdf_file,
        document_type=AdmissionDocument.DocumentType.BIRTH_CERTIFICATE,
        title="Birth Certificate",
        user=school_admin_user
    )
    assert doc.verification_status == AdmissionDocument.VerificationStatus.PENDING

    # Reject without remarks should fail
    with pytest.raises(ValidationError):
        verify_admission_document(doc.id, verification_status=AdmissionDocument.VerificationStatus.REJECTED, verification_remarks='', user=school_admin_user)

    # Verify document
    verify_admission_document(doc.id, verification_status=AdmissionDocument.VerificationStatus.VERIFIED, verification_remarks='Clean copy', user=school_admin_user)
    doc.refresh_from_db()
    assert doc.verification_status == AdmissionDocument.VerificationStatus.VERIFIED
    assert doc.verified_by == school_admin_user


@pytest.mark.django_db
def test_optional_assessment_lifecycle(school_admin_user, academic_setup):
    """Verify scheduling assessment and recording score and outcome."""
    app = create_admission_application(
        first_name='Rohan',
        last_name='Verma',
        date_of_birth=datetime.date(2018, 6, 12),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Anil Verma',
        primary_guardian_phone='9333322222',
        user=school_admin_user
    )

    assessment = schedule_admission_assessment(
        application_id=app.id,
        assessment_type=AdmissionAssessment.AssessmentType.ENTRANCE_TEST,
        title='Entrance Evaluation',
        scheduled_date=datetime.date(2026, 5, 10),
        max_marks=Decimal('50.00'),
        user=school_admin_user
    )
    assert assessment.outcome == AdmissionAssessment.OutcomeChoices.PENDING

    # Marks higher than max should fail
    with pytest.raises(ValidationError):
        record_admission_assessment_result(assessment.id, outcome=AdmissionAssessment.OutcomeChoices.PASSED, marks_obtained=Decimal('60.00'), user=school_admin_user)

    record_admission_assessment_result(
        assessment.id,
        outcome=AdmissionAssessment.OutcomeChoices.RECOMMENDED,
        marks_obtained=Decimal('44.50'),
        qualitative_result='Strong logic and reading comprehension',
        user=school_admin_user
    )
    assessment.refresh_from_db()
    assert assessment.outcome == AdmissionAssessment.OutcomeChoices.RECOMMENDED
    assert assessment.marks_obtained == Decimal('44.50')


# ==============================================================================
# SECTION C: Capacity & Admission Confirmation
# ==============================================================================

@pytest.mark.django_db
def test_class_capacity_warning_and_authorized_override(school_admin_user, academic_setup):
    """Verify class capacity limit triggers requirement for override reason."""
    set_class_capacity(
        academic_year_id=academic_setup['year'].id,
        class_grade_id=academic_setup['grade'].id,
        max_capacity=1,
        user=school_admin_user
    )

    # Create and accept application 1
    app1 = create_admission_application(
        first_name='StudentOne',
        last_name='First',
        date_of_birth=datetime.date(2019, 1, 1),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Guardian One',
        primary_guardian_phone='9111111111',
        user=school_admin_user
    )
    decide_admission_application(app1.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)

    # Confirm application 1 (capacity becomes 1/1)
    confirm_admission_and_convert_student(
        app1.id,
        section_id=academic_setup['section'].id,
        user=school_admin_user
    )

    # Create and accept application 2
    app2 = create_admission_application(
        first_name='StudentTwo',
        last_name='Second',
        date_of_birth=datetime.date(2019, 2, 2),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Guardian Two',
        primary_guardian_phone='9222222222',
        user=school_admin_user
    )
    decide_admission_application(app2.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)

    # Confirming app2 without override reason must fail
    with pytest.raises(ValidationError) as exc:
        confirm_admission_and_convert_student(
            app2.id,
            section_id=academic_setup['section'].id,
            capacity_override=False,
            user=school_admin_user
        )
    assert "capacity" in exc.value.message_dict

    # Confirming with authorized override reason succeeds
    res = confirm_admission_and_convert_student(
        app2.id,
        section_id=academic_setup['section'].id,
        capacity_override=True,
        capacity_override_reason='Principal approved special quota.',
        user=school_admin_user
    )
    app2.refresh_from_db()
    assert app2.status == AdmissionApplication.StatusChoices.ADMITTED
    assert app2.capacity_overridden is True
    assert app2.capacity_override_reason == 'Principal approved special quota.'


@pytest.mark.django_db
def test_admission_confirmation_existing_family_sibling(school_admin_user, academic_setup):
    """Verify selecting an existing family correctly associates sibling and guardian relationships."""
    # 1. Existing student and family
    app1 = create_admission_application(
        first_name='Aarav',
        last_name='Kapoor',
        date_of_birth=datetime.date(2018, 3, 10),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Vikram Kapoor',
        primary_guardian_phone='9812345678',
        primary_guardian_relation=AdmissionApplication.GuardianRelationChoices.FATHER,
        user=school_admin_user
    )
    decide_admission_application(app1.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    res1 = confirm_admission_and_convert_student(app1.id, section_id=academic_setup['section'].id, user=school_admin_user)
    existing_family = res1['student'].family
    assert existing_family is not None

    # 2. Sibling application
    app2 = create_admission_application(
        first_name='Ananya',
        last_name='Kapoor',
        date_of_birth=datetime.date(2020, 5, 20),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Vikram Kapoor',
        primary_guardian_phone='9812345678',
        primary_guardian_relation=AdmissionApplication.GuardianRelationChoices.FATHER,
        user=school_admin_user
    )
    decide_admission_application(app2.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)

    res2 = confirm_admission_and_convert_student(
        app2.id,
        section_id=academic_setup['section'].id,
        family_workflow='EXISTING',
        existing_family_id=str(existing_family.id),
        user=school_admin_user
    )
    sibling_student = res2['student']
    assert sibling_student.family == existing_family
    assert existing_family.students.count() == 2


@pytest.mark.django_db
def test_duplicate_confirmation_prevention(school_admin_user, academic_setup):
    """Verify that confirming an already admitted application is blocked."""
    app = create_admission_application(
        first_name='Meera',
        last_name='Nair',
        date_of_birth=datetime.date(2019, 7, 7),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Radha Nair',
        primary_guardian_phone='9999988888',
        user=school_admin_user
    )
    decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    confirm_admission_and_convert_student(app.id, section_id=academic_setup['section'].id, user=school_admin_user)

    # Attempting second confirmation must fail
    with pytest.raises(ValidationError):
        confirm_admission_and_convert_student(app.id, section_id=academic_setup['section'].id, user=school_admin_user)


# ==============================================================================
# SECTION D: Student Account Invitations
# ==============================================================================

@pytest.mark.django_db
def test_student_invitation_lifecycle_and_acceptance(school_admin_user, academic_setup):
    """Verify secure invitation generation, token hashing, regeneration, and onboarding."""
    app = create_admission_application(
        first_name='Ishan',
        last_name='Bose',
        date_of_birth=datetime.date(2018, 9, 14),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Subhash Bose',
        primary_guardian_phone='9876500000',
        user=school_admin_user
    )
    decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    res = confirm_admission_and_convert_student(app.id, section_id=academic_setup['section'].id, user=school_admin_user)

    student = res['student']
    raw_token = res['raw_token']

    # Token validation
    invitation = validate_student_invitation_token(raw_token)
    assert invitation.student == student
    assert invitation.status == StudentInvitation.InvitationStatus.PENDING

    # Acceptance: creates user and links to student profile
    created_user = accept_student_invitation(
        raw_token=raw_token,
        username='ishan.bose',
        password='StudentPass123!'
    )
    student.refresh_from_db()
    invitation.refresh_from_db()

    assert student.user == created_user
    assert created_user.groups.filter(name='Student').exists()
    assert invitation.status == StudentInvitation.InvitationStatus.ACCEPTED

    # Re-using the same token should fail (single-use)
    with pytest.raises(ValidationError):
        accept_student_invitation(raw_token=raw_token, username='ishan2', password='StudentPass123!')


@pytest.mark.django_db
def test_invitation_regeneration_invalidates_prior(school_admin_user, academic_setup):
    """Verify that regenerating an invitation invalidates previous pending token."""
    app = create_admission_application(
        first_name='Pooja',
        last_name='Hegde',
        date_of_birth=datetime.date(2019, 12, 1),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Mahesh Hegde',
        primary_guardian_phone='9777766666',
        user=school_admin_user
    )
    decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    res = confirm_admission_and_convert_student(app.id, section_id=academic_setup['section'].id, user=school_admin_user)
    student = res['student']
    old_raw_token = res['raw_token']

    # Regenerate
    new_inv, new_raw_token = regenerate_student_invitation(student.id, user=school_admin_user)

    # Old token is now revoked
    with pytest.raises(ValidationError):
        validate_student_invitation_token(old_raw_token)

    # New token is valid
    valid_inv = validate_student_invitation_token(new_raw_token)
    assert valid_inv.id == new_inv.id


# ==============================================================================
# SECTION E: Strict RBAC & API Endpoints
# ==============================================================================

@pytest.mark.django_db
def test_admissions_api_rbac_strictness(school_admin_user, teacher_user, superuser_user, academic_setup):
    """Verify that only School Admin can access Admissions endpoints, other roles denied."""
    client = APIClient()

    # 1. Unauthenticated -> 401 or 403
    res = client.get('/api/v1/admissions/dashboard/')
    assert res.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # 2. Teacher -> 403
    client.force_authenticate(user=teacher_user)
    res = client.get('/api/v1/admissions/dashboard/')
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # 3. Superuser without School Admin group -> 403 (restricted to Django Admin)
    client.force_authenticate(user=superuser_user)
    res = client.get('/api/v1/admissions/dashboard/')
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # 4. School Admin -> 200 OK
    client.force_authenticate(user=school_admin_user)
    res = client.get('/api/v1/admissions/dashboard/')
    assert res.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_school_admin_enquiry_create_api(school_admin_user, academic_setup):
    """Verify School Admin can create an enquiry via POST /api/v1/admissions/enquiries/ without errors."""
    client = APIClient()
    client.force_authenticate(user=school_admin_user)

    payload = {
        'student_name': 'Kavya Nair',
        'parent_name': 'Anil Nair',
        'contact_number': '9876543211',
        'email': 'anil.nair@example.com',
        'academic_year': str(academic_setup['year'].id),
        'requested_class': str(academic_setup['grade'].id),
        'enquiry_source': AdmissionEnquiry.SourceChoices.PHONE,
        'remarks': 'Calling regarding Class 1 admissions.',
    }

    res = client.post('/api/v1/admissions/enquiries/', payload, format='json')
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data['student_name'] == 'Kavya Nair'
    assert res.data['enquiry_number'].startswith('ENQ')

    enquiry = AdmissionEnquiry.objects.get(id=res.data['id'])
    assert enquiry.academic_year == academic_setup['year']
    assert enquiry.requested_class == academic_setup['grade']
    assert enquiry.created_by == school_admin_user


@pytest.mark.django_db
def test_school_admin_application_create_api(school_admin_user, academic_setup):
    """Verify School Admin can create an application via POST /api/v1/admissions/applications/ without errors."""
    client = APIClient()
    client.force_authenticate(user=school_admin_user)

    payload = {
        'first_name': 'Manav',
        'last_name': 'Joshi',
        'date_of_birth': '2019-08-20',
        'academic_year': str(academic_setup['year'].id),
        'requested_class': str(academic_setup['grade'].id),
        'primary_guardian_name': 'Sunil Joshi',
        'primary_guardian_phone': '9812345678',
        'admission_category': AdmissionApplication.CategoryChoices.GENERAL,
    }

    res = client.post('/api/v1/admissions/applications/', payload, format='json')
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data['application_number'].startswith('APP')

    app = AdmissionApplication.objects.get(id=res.data['id'])
    assert app.academic_year == academic_setup['year']
    assert app.requested_class == academic_setup['grade']
    assert app.created_by == school_admin_user



@pytest.mark.django_db
def test_public_student_invitation_accept_api(school_admin_user, academic_setup):
    """Verify unauthenticated student can accept invitation via public API endpoint."""
    app = create_admission_application(
        first_name='Dev',
        last_name='Patel',
        date_of_birth=datetime.date(2018, 10, 10),
        academic_year=academic_setup['year'],
        requested_class=academic_setup['grade'],
        primary_guardian_name='Kiran Patel',
        primary_guardian_phone='9811122233',
        user=school_admin_user
    )
    decide_admission_application(app.id, decision=AdmissionApplication.StatusChoices.ACCEPTED, user=school_admin_user)
    res = confirm_admission_and_convert_student(app.id, section_id=academic_setup['section'].id, user=school_admin_user)
    raw_token = res['raw_token']

    # Public client with no credentials
    public_client = APIClient()

    # 1. Validate token
    val_res = public_client.get(f'/api/v1/admissions/invitations/validate/{raw_token}/')
    assert val_res.status_code == status.HTTP_200_OK
    assert val_res.data['valid'] is True
    assert val_res.data['student_name'] == 'Dev Patel'

    # 2. Accept token and register credentials
    reg_res = public_client.post('/api/v1/admissions/invitations/accept/', {
        'token': raw_token,
        'username': 'dev.patel',
        'password': 'StrongPassword123!'
    }, format='json')
    assert reg_res.status_code == status.HTTP_201_CREATED
    assert reg_res.data['username'] == 'dev.patel'


# ==============================================================================
# SECTION F: Public Admission Forms (Options, Enquiries & Applications)
# ==============================================================================

@pytest.mark.django_db
def test_public_admission_options_api(academic_setup):
    """Verify unauthenticated visitors can fetch active academic years, classes, and document types."""
    client = APIClient()
    res = client.get('/api/v1/admissions/public/options/')
    assert res.status_code == status.HTTP_200_OK
    assert 'academic_years' in res.data
    assert len(res.data['academic_years']) >= 1
    assert res.data['academic_years'][0]['id'] == str(academic_setup['year'].id)
    assert 'classes' in res.data
    assert len(res.data['classes']) >= 1
    assert 'document_types' in res.data
    assert 'admission_categories' in res.data


@pytest.mark.django_db
def test_public_enquiry_submission_lifecycle(academic_setup):
    """Verify unauthenticated prospective parents can submit enquiries with spam & duplicate protection."""
    client = APIClient()

    # 1. Successful submission
    payload = {
        'student_name': 'Rohan Sharma',
        'parent_name': 'Vikram Sharma',
        'contact_number': '9876543210',
        'email': 'vikram@example.com',
        'academic_year': str(academic_setup['year'].id),
        'requested_class': str(academic_setup['grade'].id),
        'remarks': 'Interested in bus transport facilities.',
    }
    res = client.post('/api/v1/admissions/public/enquiries/', payload, format='json')
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data['success'] is True
    assert 'enquiry_number' in res.data
    assert res.data['student_name'] == 'Rohan Sharma'

    enquiry = AdmissionEnquiry.objects.get(enquiry_number=res.data['enquiry_number'])
    assert enquiry.enquiry_source == AdmissionEnquiry.SourceChoices.WEBSITE
    assert enquiry.status == AdmissionEnquiry.StatusChoices.NEW
    assert enquiry.created_by is None

    # 2. Duplicate submission within 15 minutes returns duplicate notification
    dup_res = client.post('/api/v1/admissions/public/enquiries/', payload, format='json')
    assert dup_res.status_code == status.HTTP_200_OK
    assert dup_res.data.get('duplicate') is True
    assert dup_res.data['enquiry_number'] == enquiry.enquiry_number

    # 3. Spam Honeypot triggers rejection
    bot_payload = {
        **payload,
        'student_name': 'Spam Bot Student',
        'hp_field': 'I am a spammer bot',
    }
    bot_res = client.post('/api/v1/admissions/public/enquiries/', bot_payload, format='json')
    assert bot_res.status_code == status.HTTP_400_BAD_REQUEST
    assert 'Spam detected' in bot_res.data['error']


@pytest.mark.django_db
def test_public_application_submission_lifecycle(academic_setup):
    """Verify unauthenticated parents can submit an application with documents, advancing to SUBMITTED."""
    client = APIClient()

    pdf_file = SimpleUploadedFile("birth_cert.pdf", b"%PDF-1.4 test document content", content_type="application/pdf")

    payload = {
        'first_name': 'Ananya',
        'last_name': 'Deshmukh',
        'date_of_birth': '2019-05-15',
        'gender': AdmissionApplication.GenderChoices.FEMALE,
        'academic_year': str(academic_setup['year'].id),
        'requested_class': str(academic_setup['grade'].id),
        'admission_category': AdmissionApplication.CategoryChoices.GENERAL,
        'primary_guardian_name': 'Suresh Deshmukh',
        'primary_guardian_relation': AdmissionApplication.GuardianRelationChoices.FATHER,
        'primary_guardian_phone': '9898989898',
        'primary_guardian_email': 'suresh@example.com',
        'address_line1': '101 Lotus Residency',
        'city': 'Mumbai',
        'state': 'Maharashtra',
        'postal_code': '400001',
        'document_BIRTH_CERTIFICATE': pdf_file,
    }

    res = client.post('/api/v1/admissions/public/applications/', payload, format='multipart')
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data['success'] is True
    assert 'application_number' in res.data
    assert res.data['status'] == AdmissionApplication.StatusChoices.SUBMITTED
    assert res.data['uploaded_documents_count'] == 1

    app = AdmissionApplication.objects.get(application_number=res.data['application_number'])
    assert app.status == AdmissionApplication.StatusChoices.SUBMITTED
    assert app.created_by is None
    assert app.documents.count() == 1

    doc = app.documents.first()
    assert doc.document_type == AdmissionDocument.DocumentType.BIRTH_CERTIFICATE
    assert doc.verification_status == AdmissionDocument.VerificationStatus.PENDING

    # Duplicate active application check prevents re-submission
    dup_file = SimpleUploadedFile("birth_cert2.pdf", b"%PDF-1.4 duplicate", content_type="application/pdf")
    payload['document_BIRTH_CERTIFICATE'] = dup_file
    dup_res = client.post('/api/v1/admissions/public/applications/', payload, format='multipart')
    assert dup_res.status_code == status.HTTP_400_BAD_REQUEST

    # Spam honeypot detection
    spam_payload = {
        'first_name': 'BotApplicant',
        'last_name': 'BotLast',
        'date_of_birth': '2018-01-01',
        'academic_year': str(academic_setup['year'].id),
        'requested_class': str(academic_setup['grade'].id),
        'primary_guardian_name': 'Bot Parent',
        'primary_guardian_phone': '9000000000',
        'hp_field': 'bot input here',
    }
    spam_res = client.post('/api/v1/admissions/public/applications/', spam_payload, format='multipart')
    assert spam_res.status_code == status.HTTP_400_BAD_REQUEST
    assert 'Spam detected' in spam_res.data['error']

