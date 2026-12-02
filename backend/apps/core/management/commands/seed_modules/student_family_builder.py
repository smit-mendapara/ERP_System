"""
Step 4: Families, guardians, students, student enrolments, and logins.
Enforces family-first architecture, strict unique student names, and realistic regional distribution.
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from .generator_utils import (
    pick_region,
    pick_surname_for_region,
    pick_first_name,
    generate_address,
    OCCUPATIONS
)

User = get_user_model()
DEMO_PASSWORD = "Demo@1234"

CLASS_DISTRIBUTION_TARGETS = [
    # (grade_num, total_students, count_sec_A, count_sec_B)
    (1, 30, 15, 15),
    (2, 30, 15, 15),
    (3, 30, 15, 15),
    (4, 30, 15, 15),
    (5, 30, 15, 15), # Class 1-5 = 150
    (6, 25, 13, 12),
    (7, 25, 13, 12),
    (8, 25, 13, 12), # Class 6-8 = 75
    (9, 20, 10, 10),
    (10, 20, 10, 10), # Class 9-10 = 40
    (11, 18, 9, 9),
    (12, 17, 9, 8),  # Class 11-12 = 35 -> Total = 300
]

def seed_students_and_families(context, staff_ctx, unique_gen, stdout, students_total=300):
    stdout.write(f"Seeding families, guardians, and {students_total} students...")
    rng = unique_gen.rng
    ay_curr = context['ay_curr']
    ay_prev = context['ay_prev']
    curr_classes = context['curr_classes']
    curr_sections = context['curr_sections']
    groups = staff_ctx['groups']

    Family = apps.get_model('parents', 'Family')
    Guardian = apps.get_model('parents', 'Guardian')
    FamilyGuardian = apps.get_model('parents', 'FamilyGuardian')
    Student = apps.get_model('students', 'Student')
    StudentGuardian = apps.get_model('parents', 'StudentGuardian')
    StudentEnrolment = apps.get_model('students', 'StudentEnrolment')

    # Spec distribution: 90 single-child + 70 two-child + 15 three-child + 5 four-child = 295, plus 5 single-child top-ups = 300
    # Special demo families:
    # idx 0: parent.patel -> 2 children (Classes 5-B and 8-A)
    # idx 1: parent.shah -> 1 child
    # idx 2: parent.mehta -> 1 child
    # idx 3: parent.patel2 -> 2 children
    # idx 4: parent.singh -> 1 child
    # To maintain exact 300:
    # 2-child families: idx 0, idx 3 + 68 others = 70 two-child families (140)
    # 1-child families: idx 1, idx 2, idx 4 + 92 others = 95 single-child families (95)
    # 3-child families: 15 (45)
    # 4-child families: 5 (20)
    # Total = 140 + 95 + 45 + 20 = 300 children across 185 families
    family_child_counts = [2, 1, 1, 2, 1] + [1]*92 + [2]*68 + [3]*15 + [4]*5
    assert sum(family_child_counts) == 300

    # Map class sections to slot availability
    section_map = {}
    for sec in curr_sections:
        g_num = sec.academic_class.class_grade.display_order
        section_map[(g_num, sec.name)] = sec

    # Build student slot allocations across classes (1 to 12)
    student_slots = []
    for g_num, total_cnt, cnt_a, cnt_b in CLASS_DISTRIBUTION_TARGETS:
        sec_a = section_map[(g_num, 'A')]
        sec_b = section_map[(g_num, 'B')]
        for _ in range(cnt_a):
            student_slots.append((g_num, sec_a))
        for _ in range(cnt_b):
            student_slots.append((g_num, sec_b))

    assert len(student_slots) == 300
    rng.shuffle(student_slots)

    # We will build families with realistic children ages/grades
    # Sibling pairs should have sensible grade differences (e.g. 1 to 4 years apart)
    with transaction.atomic():
        # Setup Demo Accounts to capture
        # parent.patel: 2 children in Classes 5-B and 8-A
        # parent.shah: 1 child with overdue invoice (flagged)
        # parent.mehta: 1 child, all fees paid
        # parent.patel2: 2 children, one with sibling concession
        # parent.singh: 1 child in Class 12 Science (12-A)
        # student.aarav: Class 8-A (child of parent.patel)
        # student.priya: Class 12
        # student.rohan: failed term (flagged)
        # student.ananya: top ranker (flagged)
        # student.kabir: library heavy user (flagged)
        # alumni.rahul: batch 2025 (flagged in alumni module)

        all_families = []
        all_guardians = []
        all_family_guardians = []
        all_students = []
        all_student_guardians = []
        all_enrolments = []

        slot_pointer = 0

        # Region counter for reporting
        region_counts = {'gujarat': 0, 'north_india': 0, 'other_india': 0}

        # Keep track of special family handles
        demo_family_handles = {}

        # Track demo students
        rohan_stu_found = False
        ananya_stu_found = False
        kabir_stu_found = False
        rahul_alumni_found = False

        for fam_idx, num_children in enumerate(family_child_counts):
            # Assign region according to 60/25/15 distribution
            # Force special demo parent regions:
            if fam_idx == 0:
                reg = 'gujarat'
                surname = 'Patel' # parent.patel
            elif fam_idx == 1:
                reg = 'gujarat'
                surname = 'Shah' # parent.shah
            elif fam_idx == 2:
                reg = 'gujarat'
                surname = 'Mehta' # parent.mehta
            elif fam_idx == 3:
                reg = 'gujarat'
                surname = 'Patel' # parent.patel2
            elif fam_idx == 4:
                reg = 'north_india'
                surname = 'Singh' # parent.singh
            else:
                reg = pick_region(rng)
                surname = pick_surname_for_region(reg, rng)

            region_counts[reg] += 1
            addr = generate_address(reg, rng)

            father_first = pick_first_name('MALE', reg, rng)
            mother_first = pick_first_name('FEMALE', reg, rng)
            father_full = f"{father_first} {surname}"
            mother_full = f"{mother_first} {surname}"

            father_mobile = unique_gen.generate_mobile()
            mother_mobile = unique_gen.generate_mobile()
            father_email = unique_gen.generate_email(father_first, surname)
            mother_email = unique_gen.generate_email(mother_first, surname)

            # Create Family
            fam_label = f"Family of {father_full}"
            family = Family.objects.create(
                family_label=fam_label,
                is_active=True
            )
            all_families.append(family)

            # Create Father (Primary Guardian)
            father = Guardian.objects.create(
                family=family,
                full_name=father_full,
                mobile_number=father_mobile,
                email=father_email,
                occupation=rng.choice(OCCUPATIONS),
                address=addr['full_text'],
                is_active=True
            )
            family.primary_guardian = father
            family.save(update_fields=['primary_guardian'])
            all_guardians.append(father)

            # Create Mother (Secondary Guardian)
            mother = Guardian.objects.create(
                family=family,
                full_name=mother_full,
                mobile_number=mother_mobile,
                email=mother_email,
                occupation=rng.choice(OCCUPATIONS),
                address=addr['full_text'],
                is_active=True
            )
            all_guardians.append(mother)

            # FamilyGuardian links
            all_family_guardians.append(FamilyGuardian(family=family, guardian=father, is_primary=True))
            all_family_guardians.append(FamilyGuardian(family=family, guardian=mother, is_primary=False))

            # Store demo family pointers
            if fam_idx == 0:
                demo_family_handles['patel'] = (family, father, mother)
            elif fam_idx == 1:
                demo_family_handles['shah'] = (family, father, mother)
            elif fam_idx == 2:
                demo_family_handles['mehta'] = (family, father, mother)
            elif fam_idx == 3:
                demo_family_handles['patel2'] = (family, father, mother)
            elif fam_idx == 4:
                demo_family_handles['singh'] = (family, father, mother)

            # Allocate children for this family
            # Ensure specific assignments for demo parents:
            # parent.patel: 2 children in Classes 5-B and 8-A
            if fam_idx == 0:
                family_children_slots = [
                    (5, section_map[(5, 'B')]),
                    (8, section_map[(8, 'A')])
                ]
            # parent.singh: 1 child in Class 12 Science (12-A)
            elif fam_idx == 4:
                family_children_slots = [
                    (12, section_map[(12, 'A')])
                ]
            else:
                family_children_slots = []
                for child_idx in range(num_children):
                    family_children_slots.append(student_slots[slot_pointer])
                    slot_pointer += 1

            for c_i, (g_num, section) in enumerate(family_children_slots):
                # Gender
                gender = 'MALE' if (fam_idx + c_i) % 2 == 0 else 'FEMALE'

                # Check if this child should be a specific demo student
                first_name = None
                if fam_idx == 0 and g_num == 8: # Aarav Patel in Class 8-A
                    first_name = "Aarav"
                elif fam_idx == 4 and g_num == 12: # Priya Singh in Class 12
                    first_name = "Priya"
                elif not rohan_stu_found and g_num == 9 and gender == 'MALE':
                    first_name = "Rohan"
                    rohan_stu_found = True
                elif not ananya_stu_found and g_num == 10 and gender == 'FEMALE':
                    first_name = "Ananya"
                    ananya_stu_found = True
                elif not kabir_stu_found and g_num == 7 and gender == 'MALE':
                    first_name = "Kabir"
                    kabir_stu_found = True
                elif not rahul_alumni_found and g_num == 12 and gender == 'MALE':
                    first_name = "Rahul"
                    rahul_alumni_found = True

                if not first_name:
                    first_name, _ = unique_gen.generate_unique_student_name(gender, reg, surname)
                else:
                    unique_gen.used_student_names.add((first_name, surname))

                adm_no = f"STU2026{len(all_students)+1:04d}"
                s_email = unique_gen.generate_email(first_name, surname)
                s_mobile = unique_gen.generate_mobile()

                # Approximate birth date based on class
                birth_year = 2026 - (5 + g_num)
                dob = datetime.date(birth_year, rng.randint(1, 12), rng.randint(1, 28))

                # Mark ~25 students as LEFT (mostly from older grades or previous year)
                # Ensure demo students are NOT left
                is_demo_child = (fam_idx < 5)
                is_left = (not is_demo_child and len(all_students) % 12 == 0 and len([s for s in all_students if s.status == 'LEFT']) < 25)
                status = 'LEFT' if is_left else 'ACTIVE'

                student = Student(
                    admission_number=adm_no,
                    first_name=first_name,
                    middle_name=father_first,
                    last_name=surname,
                    date_of_birth=dob,
                    gender=gender,
                    blood_group=rng.choice(['A+', 'B+', 'O+', 'AB+', 'A-']),
                    email=s_email,
                    mobile_number=s_mobile,
                    family=family,
                    address_line1=addr['address_line1'],
                    address_line2=addr['address_line2'],
                    city=addr['city'],
                    state=addr['state'],
                    postal_code=addr['postal_code'],
                    emergency_contact_name=father_full,
                    emergency_contact_number=father_mobile,
                    status=status
                )
                all_students.append(student)

                # Link Student to Guardians
                all_student_guardians.append((student, father, 'FATHER'))
                all_student_guardians.append((student, mother, 'MOTHER'))

                # Enrolment
                all_enrolments.append((student, section.academic_class, section, g_num, status))

        # Bulk create FamilyGuardians
        FamilyGuardian.objects.bulk_create(all_family_guardians, batch_size=1000)

        # Bulk create Students
        Student.objects.bulk_create(all_students, batch_size=1000)

        # Re-fetch students from DB to have IDs
        adm_to_student = {s.admission_number: s for s in Student.objects.filter(admission_number__startswith="STU2026")}

        # Create StudentGuardian records
        sg_objects = []
        for stu_inst, grd_inst, rel_type in all_student_guardians:
            persisted_stu = adm_to_student[stu_inst.admission_number]
            sg_objects.append(StudentGuardian(
                student=persisted_stu,
                guardian=grd_inst,
                relationship_type=rel_type
            ))
        StudentGuardian.objects.bulk_create(sg_objects, batch_size=1000)

        # Create StudentEnrolments (300 current year, ~150 previous year)
        enrolment_objects = []
        roll_tracker = {} # (section_id) -> int

        for stu_inst, ac_curr, sec_curr, g_num, s_status in all_enrolments:
            persisted_stu = adm_to_student[stu_inst.admission_number]
            sec_id = sec_curr.id
            roll_tracker[sec_id] = roll_tracker.get(sec_id, 0) + 1
            roll_str = f"{roll_tracker[sec_id]:02d}"

            # Current year enrolment
            enr_status = 'ACTIVE' if s_status == 'ACTIVE' else 'WITHDRAWN'
            enrolment_objects.append(StudentEnrolment(
                student=persisted_stu,
                academic_year=ay_curr,
                academic_class=ac_curr,
                section=sec_curr,
                roll_number=roll_str,
                enrolment_date=datetime.date(2026, 4, 1),
                status=enr_status
            ))

        StudentEnrolment.objects.bulk_create(enrolment_objects, batch_size=1000)

        # Seed previous year enrolments for ~150 students (classes 2-12)
        # They were in (g_num - 1) in previous year
        prev_enrolments = []
        prev_classes = context['prev_classes']
        prev_sections = context['prev_sections']
        prev_sec_map = {(sec.academic_class.class_grade.display_order, sec.name): sec for sec in prev_sections}

        for stu_inst, ac_curr, sec_curr, g_num, s_status in all_enrolments[:150]:
            if g_num > 1:
                persisted_stu = adm_to_student[stu_inst.admission_number]
                prev_g_num = g_num - 1
                prev_sec = prev_sec_map.get((prev_g_num, sec_curr.name))
                if prev_sec:
                    prev_enrolments.append(StudentEnrolment(
                        student=persisted_stu,
                        academic_year=ay_prev,
                        academic_class=prev_sec.academic_class,
                        section=prev_sec,
                        roll_number="01",
                        enrolment_date=datetime.date(2025, 4, 1),
                        status='PROMOTED'
                    ))

        StudentEnrolment.objects.bulk_create(prev_enrolments, batch_size=1000)

        # Step 4.2: Create Parent Logins (5 demo parents)
        demo_parent_accounts = [
            ("parent.patel", "patel", "2 children in Classes 5-B and 8-A"),
            ("parent.shah", "shah", "1 child with overdue invoice"),
            ("parent.mehta", "mehta", "1 child, all fees paid"),
            ("parent.patel2", "patel2", "2 children, one with sibling concession"),
            ("parent.singh", "singh", "1 child in Class 12 Science"),
        ]
        demo_parents = {}
        for username, handle, desc in demo_parent_accounts:
            fam, father, mother = demo_family_handles[handle]
            u, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': father.full_name.split()[0],
                    'last_name': father.full_name.split()[-1],
                    'email': father.email,
                    'is_staff': False,
                    'is_active': True
                }
            )
            u.set_password(DEMO_PASSWORD)
            u.save()
            u.groups.add(groups['Parent'], groups['Guardian'])
            father.user = u
            father.save(update_fields=['user'])
            demo_parents[username] = (u, father, fam)

        # Step 4.3: Create Student Logins (5 demo students)
        # Find students corresponding to the demo specs:
        # 1. student.aarav: Aarav Patel (Class 8-A)
        # 2. student.priya: Priya Singh (Class 12)
        # 3. student.rohan: Class 9
        # 4. student.ananya: Class 10 (top ranker)
        # 5. student.kabir: Class 7 (library heavy user)

        aarav_stu = Student.objects.filter(first_name="Aarav", last_name="Patel").first()
        priya_stu = Student.objects.filter(first_name="Priya", last_name="Singh").first()
        rohan_stu = Student.objects.filter(first_name="Rohan", enrolments__academic_class__class_grade__display_order=9).first()
        ananya_stu = Student.objects.filter(first_name="Ananya", enrolments__academic_class__class_grade__display_order=10).first()
        kabir_stu = Student.objects.filter(first_name="Kabir", enrolments__academic_class__class_grade__display_order=7).first()

        demo_student_accounts = [
            ("student.aarav", aarav_stu, "own report card visible"),
            ("student.priya", priya_stu, "own report card visible"),
            ("student.rohan", rohan_stu, "has a failing subject"),
            ("student.ananya", ananya_stu, "top ranker"),
            ("student.kabir", kabir_stu, "has 3 active loans and a fine"),
        ]
        demo_students = {}
        for username, stu_obj, desc in demo_student_accounts:
            if stu_obj:
                u, _ = User.objects.get_or_create(
                    username=username,
                    defaults={
                        'first_name': stu_obj.first_name,
                        'last_name': stu_obj.last_name,
                        'email': stu_obj.email,
                        'is_staff': False,
                        'is_active': True
                    }
                )
                u.set_password(DEMO_PASSWORD)
                u.save()
                u.groups.add(groups['Student'])
                stu_obj.user = u
                stu_obj.save(update_fields=['user'])
                demo_students[username] = (u, stu_obj)

    stdout.write(f"Created {len(all_families)} families, {len(all_guardians)} guardians, {len(all_students)} students.")
    return {
        'all_students': list(Student.objects.all()),
        'all_guardians': all_guardians,
        'all_families': all_families,
        'region_counts': region_counts,
        'demo_parents': demo_parents,
        'demo_students': demo_students,
        'aarav_stu': aarav_stu,
        'priya_stu': priya_stu,
        'rohan_stu': rohan_stu,
        'ananya_stu': ananya_stu,
        'kabir_stu': kabir_stu,
    }
