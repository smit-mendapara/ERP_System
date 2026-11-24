from django.db.models import Q, Count
from django.utils import timezone
from .models import (
    AdmissionEnquiry,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionAssessment,
    ClassCapacity,
    StudentInvitation,
)


def get_admission_enquiries(params=None):
    """
    Retrieve filtered and searched admission enquiries.
    """
    qs = AdmissionEnquiry.objects.select_related(
        'academic_year', 'requested_class', 'created_by'
    ).all()

    if not params:
        return qs

    search = params.get('search')
    if search:
        search = search.strip()
        qs = qs.filter(
            Q(student_name__icontains=search) |
            Q(parent_name__icontains=search) |
            Q(enquiry_number__icontains=search) |
            Q(contact_number__icontains=search) |
            Q(email__icontains=search)
        )

    academic_year = params.get('academic_year')
    if academic_year:
        qs = qs.filter(academic_year_id=academic_year)

    requested_class = params.get('requested_class')
    if requested_class:
        qs = qs.filter(requested_class_id=requested_class)

    status = params.get('status')
    if status:
        qs = qs.filter(status=status)

    enquiry_source = params.get('enquiry_source')
    if enquiry_source:
        qs = qs.filter(enquiry_source=enquiry_source)

    date_from = params.get('date_from')
    if date_from:
        qs = qs.filter(enquiry_date__gte=date_from)

    date_to = params.get('date_to')
    if date_to:
        qs = qs.filter(enquiry_date__lte=date_to)

    return qs


def get_admission_enquiry_by_id(enquiry_id):
    """
    Retrieve single enquiry by UUID.
    """
    return AdmissionEnquiry.objects.select_related(
        'academic_year', 'requested_class', 'created_by', 'updated_by'
    ).get(id=enquiry_id)


def get_admission_applications(params=None):
    """
    Retrieve filtered and searched admission applications.
    """
    qs = AdmissionApplication.objects.select_related(
        'academic_year', 'requested_class', 'student', 'confirmed_enrolment',
        'enquiry', 'created_by'
    ).prefetch_related('documents', 'assessments').all()

    if not params:
        return qs

    search = params.get('search')
    if search:
        search = search.strip()
        qs = qs.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(application_number__icontains=search) |
            Q(primary_guardian_name__icontains=search) |
            Q(primary_guardian_phone__icontains=search) |
            Q(email__icontains=search) |
            Q(mobile_number__icontains=search)
        )

    academic_year = params.get('academic_year')
    if academic_year:
        qs = qs.filter(academic_year_id=academic_year)

    requested_class = params.get('requested_class')
    if requested_class:
        qs = qs.filter(requested_class_id=requested_class)

    status = params.get('status')
    if status:
        qs = qs.filter(status=status)

    admission_category = params.get('admission_category')
    if admission_category:
        qs = qs.filter(admission_category=admission_category)

    date_from = params.get('date_from')
    if date_from:
        qs = qs.filter(application_date__gte=date_from)

    date_to = params.get('date_to')
    if date_to:
        qs = qs.filter(application_date__lte=date_to)

    enquiry_source = params.get('enquiry_source')
    if enquiry_source:
        qs = qs.filter(enquiry__enquiry_source=enquiry_source)

    doc_status = params.get('document_status')
    if doc_status:
        qs = qs.filter(documents__verification_status=doc_status).distinct()

    return qs


def get_admission_application_by_id(application_id):
    """
    Retrieve detailed application record with preloaded documents and assessments.
    """
    return AdmissionApplication.objects.select_related(
        'academic_year', 'requested_class', 'student', 'confirmed_enrolment',
        'enquiry', 'created_by', 'updated_by'
    ).prefetch_related('documents', 'assessments', 'student_invitations').get(id=application_id)


def get_admission_dashboard_metrics(academic_year_id=None) -> dict:
    """
    Calculate summary indicators and conversion metrics for the admissions dashboard.
    """
    enquiries_qs = AdmissionEnquiry.objects.all()
    apps_qs = AdmissionApplication.objects.all()

    if academic_year_id:
        enquiries_qs = enquiries_qs.filter(academic_year_id=academic_year_id)
        apps_qs = apps_qs.filter(academic_year_id=academic_year_id)

    total_enquiries = enquiries_qs.count()
    total_apps = apps_qs.count()

    status_counts = {
        'draft': apps_qs.filter(status=AdmissionApplication.StatusChoices.DRAFT).count(),
        'submitted': apps_qs.filter(status=AdmissionApplication.StatusChoices.SUBMITTED).count(),
        'under_review': apps_qs.filter(status=AdmissionApplication.StatusChoices.UNDER_REVIEW).count(),
        'documents_pending': apps_qs.filter(status=AdmissionApplication.StatusChoices.DOCUMENTS_PENDING).count(),
        'verified': apps_qs.filter(status=AdmissionApplication.StatusChoices.VERIFIED).count(),
        'accepted': apps_qs.filter(status=AdmissionApplication.StatusChoices.ACCEPTED).count(),
        'rejected': apps_qs.filter(status=AdmissionApplication.StatusChoices.REJECTED).count(),
        'waitlisted': apps_qs.filter(status=AdmissionApplication.StatusChoices.WAITLISTED).count(),
        'withdrawn': apps_qs.filter(status=AdmissionApplication.StatusChoices.WITHDRAWN).count(),
        'admitted': apps_qs.filter(status=AdmissionApplication.StatusChoices.ADMITTED).count(),
    }

    # Conversion rate: admitted / total_applications * 100
    conversion_rate = round((status_counts['admitted'] / total_apps * 100), 1) if total_apps > 0 else 0.0

    # Documents pending verification count
    pending_docs_count = AdmissionDocument.objects.filter(
        verification_status=AdmissionDocument.VerificationStatus.PENDING
    ).count()

    return {
        'total_enquiries': total_enquiries,
        'total_applications': total_apps,
        'status_counts': status_counts,
        'conversion_rate': conversion_rate,
        'pending_documents_count': pending_docs_count,
    }


def get_admission_reports(academic_year_id=None) -> dict:
    """
    Generate grouped reports:
    - Admissions by requested class grade
    - Admissions by enquiry source
    - Admissions by application status
    """
    apps_qs = AdmissionApplication.objects.all()
    enquiries_qs = AdmissionEnquiry.objects.all()

    if academic_year_id:
        apps_qs = apps_qs.filter(academic_year_id=academic_year_id)
        enquiries_qs = enquiries_qs.filter(academic_year_id=academic_year_id)

    # By class breakdown
    class_stats = apps_qs.values(
        'requested_class__id', 'requested_class__name'
    ).annotate(
        total_applications=Count('id'),
        admitted_count=Count('id', filter=Q(status=AdmissionApplication.StatusChoices.ADMITTED)),
        accepted_count=Count('id', filter=Q(status=AdmissionApplication.StatusChoices.ACCEPTED)),
        rejected_count=Count('id', filter=Q(status=AdmissionApplication.StatusChoices.REJECTED)),
    ).order_by('requested_class__name')

    # By enquiry source
    source_stats = enquiries_qs.values('enquiry_source').annotate(
        total=Count('id')
    ).order_by('-total')

    # Status distribution
    status_stats = apps_qs.values('status').annotate(
        total=Count('id')
    ).order_by('-total')

    return {
        'by_class': list(class_stats),
        'by_source': list(source_stats),
        'by_status': list(status_stats),
    }


def get_student_invitation_by_student_id(student_id):
    """
    Retrieve latest student portal invitation for a student.
    """
    return StudentInvitation.objects.filter(student_id=student_id).order_by('-created_at').first()
