"""
Step 8: Certificates and Alumni.
Targets:
- Certificate templates (5) + Certificates issued (200) + Requests (15)
- Mix: TC (40), Bonafide (100), Character (30), Migration (20), Conduct (10)
- Alumni batches (3: 2024, 2025, 2026) + Alumni profiles (40) from Left/Graduated students
- Demo alumni login: alumni.rahul (Batch 2025)
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from certificates.services import (
    build_academic_year_short_code,
    allocate_certificate_number,
    build_template_context,
    render_html_template,
    generate_verification_code
)

User = get_user_model()
DEMO_PASSWORD = "Demo@1234"

def seed_certificates_and_alumni(context, staff_ctx, student_ctx, unique_gen, stdout):
    stdout.write("Seeding certificates (200 issued, 15 requests) and alumni (3 batches, 40 profiles)...")
    rng = unique_gen.rng
    ay_curr = context['ay_curr']
    ay_prev = context['ay_prev']
    all_students = student_ctx['all_students']
    principal_user = User.objects.get(username="principal")
    groups = staff_ctx['groups']

    CertificateType = apps.get_model('certificates', 'CertificateType')
    CertificateTemplate = apps.get_model('certificates', 'CertificateTemplate')
    CertificateTemplateVersion = apps.get_model('certificates', 'CertificateTemplateVersion')
    Certificate = apps.get_model('certificates', 'Certificate')
    CertificateRequest = apps.get_model('certificates', 'CertificateRequest')
    PassingOutBatch = apps.get_model('alumni', 'PassingOutBatch')
    AlumniProfile = apps.get_model('alumni', 'AlumniProfile')
    Student = apps.get_model('students', 'Student')
    StudentEnrolment = apps.get_model('students', 'StudentEnrolment')

    with transaction.atomic():
        cert_types = {ct.code: ct for ct in CertificateType.objects.all()}

        # 1. Certificates Issued (200 total)
        # Spec distribution: Bonafide (100), TC (40), Character (30), Migration (20), Conduct (10)
        # Each student gets at most 1 certificate of a lifetime-unique type
        cert_plan = (
            [('BONAFIDE', 100)] +
            [('TC', 40)] +
            [('CHARACTER', 30)] +
            [('MIGRATION', 20)] +
            [('CONDUCT', 10)]
        )

        enrolment_map = {
            enr.student_id: enr
            for enr in StudentEnrolment.objects.filter(academic_year=ay_curr).select_related('academic_class', 'section')
        }

        # Track students who get TC (they should be status='LEFT')
        left_students = [s for s in all_students if s.status == 'LEFT']
        active_students = [s for s in all_students if s.status == 'ACTIVE']

        assigned_stu_pointer = 0
        certificates_to_create = []

        now_dt = datetime.datetime(2026, 11, 20, 12, 0, tzinfo=datetime.timezone.utc)

        for code, count in cert_plan:
            ct = cert_types[code]
            template = ct.templates.filter(is_active=True).first()
            template_version = template.latest_version if template else None

            for i in range(count):
                if code == 'TC':
                    # TC goes to Left students
                    if i < len(left_students):
                        stu = left_students[i]
                    else:
                        stu = active_students[assigned_stu_pointer % len(active_students)]
                        assigned_stu_pointer += 1
                        stu.status = 'LEFT'
                        stu.save(update_fields=['status'])
                else:
                    stu = active_students[assigned_stu_pointer % len(active_students)]
                    assigned_stu_pointer += 1

                enr = enrolment_map.get(stu.id)
                num, seq_val = allocate_certificate_number(ct, ay_curr)
                v_code = generate_verification_code()
                v_url = f"https://demopublicschool.org/verify/{v_code}"

                custom_inputs = {}
                if code == 'TC':
                    custom_inputs = {
                        'leaving_date': "2026-03-31",
                        'reason_for_leaving': "Parent job transfer to another city",
                        'conduct': "Good",
                        'last_studied_class': enr.academic_class.class_grade.name if enr else "Class 10",
                        'promoted_to_class': "Promoted to higher class",
                        'date_of_application': "2026-04-10"
                    }
                elif code == 'BONAFIDE':
                    custom_inputs = {'purpose': "Passport application / Educational scholarship"}
                elif code == 'CHARACTER':
                    custom_inputs = {
                        'conduct_rating': "Good",
                        'character_remarks': "Exemplary moral character and active participation in school events."
                    }
                elif code == 'MIGRATION':
                    custom_inputs = {
                        'destination_board': "Central Board of Secondary Education (CBSE)",
                        'board_name': "Central Board of Secondary Education (CBSE)"
                    }
                elif code == 'CONDUCT':
                    custom_inputs = {
                        'conduct_remarks': "Exemplary conduct and adherence to school discipline.",
                        'conduct_grade': "Excellent"
                    }

                ctx = build_template_context(
                    student=stu,
                    enrolment=enr,
                    cert_type=ct,
                    certificate_number=num,
                    verification_code=v_code,
                    verification_url=v_url,
                    issue_date=now_dt.date(),
                    valid_until=now_dt.date() + datetime.timedelta(days=ct.validity_days) if ct.validity_days else None,
                    custom_inputs=custom_inputs
                )
                rendered_html = render_html_template(template_version.html_content, ctx)

                certificates_to_create.append(Certificate(
                    student=stu,
                    certificate_type=ct,
                    template_version=template_version,
                    academic_year=ay_curr,
                    number=num,
                    sequence_value=seq_val,
                    status=Certificate.StatusChoices.ISSUED,
                    verification_code=v_code,
                    rendered_html=rendered_html,
                    student_snapshot={'full_name': stu.full_name, 'admission_number': stu.admission_number},
                    enrolment_snapshot={'class_name': enr.academic_class.class_grade.name if enr else ""},
                    custom_snapshot=custom_inputs,
                    valid_until=now_dt.date() + datetime.timedelta(days=ct.validity_days) if ct.validity_days else None,
                    issued_by=principal_user,
                    issued_at=now_dt
                ))

        Certificate.objects.bulk_create(certificates_to_create, batch_size=1000)
        stdout.write(f"  Issued {len(certificates_to_create)} official certificates.")

        # 2. Certificate Requests (15 requests)
        cert_requests = []
        for r_idx in range(15):
            stu = active_students[(r_idx * 11) % len(active_students)]
            ct = cert_types['BONAFIDE' if r_idx % 2 == 0 else 'CHARACTER']
            status = 'PENDING' if r_idx < 10 else ('APPROVED' if r_idx < 13 else 'REJECTED')

            cert_requests.append(CertificateRequest(
                student=stu,
                certificate_type=ct,
                requested_by_user=stu.family.primary_guardian.user if stu.family.primary_guardian and stu.family.primary_guardian.user else principal_user,
                requested_by_role='PARENT',
                input_values={'purpose': 'Visa / Bank Account Verification'},
                status=status,
                reviewed_by=principal_user if status != 'PENDING' else None,
                reviewed_at=now_dt if status != 'PENDING' else None,
                rejection_reason="Incomplete supporting documents" if status == 'REJECTED' else ""
            ))
        CertificateRequest.objects.bulk_create(cert_requests, batch_size=1000)

        # 3. Alumni Batches (3 batches: Batch 2024, Batch 2025, Batch 2026)
        class_12_curr = context['curr_classes'][-1]
        class_12_prev = context['prev_classes'][-1]

        batch_2024, _ = PassingOutBatch.objects.get_or_create(
            name="Batch of 2024",
            graduating_academic_year=ay_prev,
            graduating_class=class_12_prev,
            defaults={'is_active': True, 'created_by': principal_user}
        )
        batch_2025, _ = PassingOutBatch.objects.get_or_create(
            name="Batch of 2025",
            graduating_academic_year=ay_prev,
            graduating_class=class_12_prev,
            defaults={'is_active': True, 'created_by': principal_user}
        )
        batch_2026, _ = PassingOutBatch.objects.get_or_create(
            name="Batch of 2026",
            graduating_academic_year=ay_curr,
            graduating_class=class_12_curr,
            defaults={'is_active': True, 'created_by': principal_user}
        )
        batches = [batch_2024, batch_2025, batch_2026]

        # 4. Alumni Profiles (40 profiles from Left/Senior students)
        # One demo alumni: alumni.rahul in Batch 2025
        # Pick Rahul student if exists, or candidates
        rahul_student = Student.objects.filter(first_name="Rahul").first()
        alumni_candidates = list(Student.objects.filter(status='LEFT'))
        if rahul_student and rahul_student not in alumni_candidates:
            alumni_candidates.insert(0, rahul_student)

        if len(alumni_candidates) < 40:
            extra_needed = 40 - len(alumni_candidates)
            extra_seniors = list(Student.objects.filter(status='ACTIVE', enrolments__academic_class__class_grade__display_order=12).exclude(id__in=[s.id for s in alumni_candidates])[:extra_needed])
            for es in extra_seniors:
                es.status = 'GRADUATED'
                es.save(update_fields=['status'])
            alumni_candidates.extend(extra_seniors)

        alumni_profiles_to_create = []

        # Ensure first candidate is named Rahul and belongs to Batch 2025
        if not rahul_student:
            rahul_student = alumni_candidates[0]
            rahul_student.first_name = "Rahul"
            rahul_student.save(update_fields=['first_name'])

        # Create auth login for alumni.rahul
        u_rahul, _ = User.objects.get_or_create(
            username="alumni.rahul",
            defaults={
                'first_name': "Rahul",
                'last_name': rahul_student.last_name,
                'email': rahul_student.email,
                'is_staff': False,
                'is_active': True
            }
        )
        u_rahul.set_password(DEMO_PASSWORD)
        u_rahul.save()
        u_rahul.groups.add(groups['Student'])
        rahul_student.user = u_rahul
        rahul_student.save(update_fields=['user'])

        higher_ed_institutions = [
            ("IIT Bombay", "B.Tech.", "Computer Science", 2025),
            ("BITS Pilani", "B.E.", "Electrical Engineering", 2025),
            ("IIM Ahmedabad (IPM)", "BBA+MBA", "Management", 2024),
            ("NID Ahmedabad", "B.Des.", "Product Design", 2025),
            ("Gujarat University", "B.Com.", "Accounting & Finance", 2024),
            ("AIIMS New Delhi", "MBBS", "Medicine", 2025),
            ("National Law University", "B.A. LL.B.", "Corporate Law", 2024),
            ("DA-IICT Gandhinagar", "B.Tech.", "Information Technology", 2025)
        ]

        occupations = [
            ("Associate Software Engineer", "Tata Consultancy Services"),
            ("Analyst", "Deloitte India"),
            ("Founder & CEO", "NextGen Edutech"),
            ("Research Intern", "ISRO Space Applications Centre"),
            ("Junior Architect", "HCP Design and Project Management"),
            ("Consulting Associate", "KPMG India")
        ]

        for idx, stu in enumerate(alumni_candidates[:40]):
            b = batches[1] if idx == 0 else batches[idx % 3] # Batch 2025 for Rahul
            hed = higher_ed_institutions[idx % len(higher_ed_institutions)]
            occ = occupations[idx % len(occupations)]

            alumni_profiles_to_create.append(AlumniProfile(
                student=stu,
                batch=b,
                contact_mobile=stu.mobile_number,
                contact_email=stu.email,
                current_address=stu.address_line1,
                current_city=stu.city,
                current_country="India",
                higher_education_institution=hed[0],
                higher_education_degree=hed[1],
                higher_education_field=hed[2],
                higher_education_year=hed[3],
                occupation_title=occ[0],
                occupation_organisation=occ[1],
                linkedin_url=f"https://linkedin.com/in/{stu.first_name.lower()}-{stu.last_name.lower()}",
                bio=f"Proud alumnus of Demo Public School, currently pursuing career in {hed[2]}.",
                achievements="School House Captain, CBSE State Level Science Quiz Finalist",
                promoted_by=principal_user,
                promoted_at=now_dt
            ))

        AlumniProfile.objects.bulk_create(alumni_profiles_to_create, batch_size=1000)
        stdout.write(f"  Created {len(alumni_profiles_to_create)} alumni profiles across 3 batches.")
