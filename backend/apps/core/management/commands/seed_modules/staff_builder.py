"""
Step 3: Staff profiles, user accounts, groups, teacher assignments, and timetables.
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from .generator_utils import (
    pick_staff_region,
    pick_surname_for_region,
    pick_first_name,
    generate_address
)

User = get_user_model()
DEMO_PASSWORD = "Demo@1234"

STAFF_ROLES_SPEC = [
    # count, category_code, dept_code, desig_name, desig_code, group_name, is_teaching
    (1, "ADMIN", "ADMIN_MGMT", "Principal", "PRIN", "Principal", False),
    (1, "ADMIN", "ADMIN_MGMT", "Vice Principal", "VP", "Staff", False),
    (4, "TEACHING", "ACADEMIC", "HOD", "HOD", "Teacher", True),
    (35, "TEACHING", "ACADEMIC", "Teacher", "TGT_PGT", "Teacher", True),
    (1, "LIBRARY", "LIBRARY_DEPT", "Librarian", "LIB", "Librarian", False),
    (1, "ADMIN", "FINANCE", "Accountant", "ACCT", "Accountant", False),
    (2, "ADMIN", "ADMIN_MGMT", "Admin Clerk", "CLERK", "Staff", False),
    (1, "ADMIN", "ADMIN_MGMT", "Receptionist", "RECEPT", "Receptionist", False),
    (4, "SUPPORT", "SUPPORT_DEPT", "Support Staff", "SUPP", "Staff", False),
]

def seed_staff_and_timetables(context, unique_gen, stdout, staff_total=50):
    stdout.write(f"Seeding {staff_total} staff members, credentials, and assignments...")
    with transaction.atomic():
        StaffCategory = apps.get_model('staff', 'StaffCategory')
        Department = apps.get_model('staff', 'Department')
        Designation = apps.get_model('staff', 'Designation')
        Staff = apps.get_model('staff', 'Staff')
        ClassTeacherAssignment = apps.get_model('staff', 'ClassTeacherAssignment')
        SubjectTeacherAssignment = apps.get_model('staff', 'SubjectTeacherAssignment')
        TimetableEntry = apps.get_model('timetables', 'TimetableEntry')

        # Ensure categories
        cats = {
            'ADMIN': StaffCategory.objects.get_or_create(code='ADMIN', defaults={'name': 'Administrative', 'is_teaching': False})[0],
            'TEACHING': StaffCategory.objects.get_or_create(code='TEACHING', defaults={'name': 'Teaching', 'is_teaching': True})[0],
            'LIBRARY': StaffCategory.objects.get_or_create(code='LIBRARY', defaults={'name': 'Library', 'is_teaching': False})[0],
            'SUPPORT': StaffCategory.objects.get_or_create(code='SUPPORT', defaults={'name': 'Support Staff', 'is_teaching': False})[0],
        }
        # Explicitly ensure is_teaching is True for TEACHING category in case it was created earlier with False
        cats['TEACHING'].is_teaching = True
        cats['TEACHING'].save(update_fields=['is_teaching'])

        # Ensure departments
        depts = {
            'ADMIN_MGMT': Department.objects.get_or_create(code='ADMIN_MGMT', defaults={'name': 'Administration & Management'})[0],
            'ACADEMIC': Department.objects.get_or_create(code='ACADEMIC', defaults={'name': 'Academic & Faculty'})[0],
            'LIBRARY_DEPT': Department.objects.get_or_create(code='LIBRARY_DEPT', defaults={'name': 'Library Services'})[0],
            'FINANCE': Department.objects.get_or_create(code='FINANCE', defaults={'name': 'Finance & Accounts'})[0],
            'SUPPORT_DEPT': Department.objects.get_or_create(code='SUPPORT_DEPT', defaults={'name': 'Operations & Maintenance'})[0],
        }

        # Ensure designations
        desigs = {}
        for _, cat_code, dept_code, desig_name, desig_code, _, _ in STAFF_ROLES_SPEC:
            d, _ = Designation.objects.get_or_create(
                code=desig_code,
                defaults={'name': desig_name, 'department': depts[dept_code]}
            )
            desigs[desig_code] = d

        # Ensure groups exist
        all_group_names = ['School Admin', 'Principal', 'Teacher', 'Class Teacher', 'Parent', 'Student', 'Accountant', 'Librarian', 'Receptionist', 'Staff', 'Guardian']
        groups = {g_name: Group.objects.get_or_create(name=g_name)[0] for g_name in all_group_names}

        # Build list of 50 staff specs
        staff_plan = []
        for count, cat_code, dept_code, desig_name, desig_code, group_name, is_teaching in STAFF_ROLES_SPEC:
            for _ in range(count):
                staff_plan.append((cat_code, dept_code, desig_code, group_name, is_teaching))

        # Adjust plan if staff_total != 50
        while len(staff_plan) < staff_total:
            staff_plan.append(("TEACHING", "ACADEMIC", "TGT_PGT", "Teacher", True))
        staff_plan = staff_plan[:staff_total]

        # Specific demo usernames mapping
        # 1. principal -> Principal
        # 2. accountant -> Accountant
        # 3. librarian -> Librarian
        # 4. teacher.8a -> Class Teacher of 8-A
        # 5. teacher.maths -> Subject Teacher (Maths)
        # 6. schooladmin / admin -> School Admin (handled in accounts)

        rng = unique_gen.rng
        staff_objects = []
        teaching_staff = []

        special_usernames = {
            0: "principal",
            39: "teacher.8a",
            40: "teacher.maths",
            41: "librarian",
            42: "accountant"
        }

        for idx, (cat_code, dept_code, desig_code, group_name, is_teach) in enumerate(staff_plan):
            emp_id = f"EMP2026{idx+1:04d}"
            reg = pick_staff_region(rng)
            gender = 'MALE' if rng.random() < 0.45 else 'FEMALE'
            last_name = pick_surname_for_region(reg, rng)
            first_name = pick_first_name(gender, reg, rng)
            full_name = f"{first_name} {last_name}"
            mobile = unique_gen.generate_mobile()
            email = unique_gen.generate_email(first_name, last_name)
            addr = generate_address(reg, rng)['full_text']

            # Resolve username
            if idx in special_usernames:
                uname = special_usernames[idx]
            else:
                uname = emp_id.lower()

            # Create User
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email,
                    'is_staff': True,
                    'is_active': True
                }
            )
            user.set_password(DEMO_PASSWORD)
            user.save()

            # Assign groups
            user.groups.add(groups['Staff'])
            if group_name in groups:
                user.groups.add(groups[group_name])

            # Create Staff record
            staff_obj, _ = Staff.objects.get_or_create(
                employee_id=emp_id,
                defaults={
                    'user': user,
                    'full_name': full_name,
                    'category': cats[cat_code],
                    'department': depts[dept_code],
                    'designation': desigs[desig_code],
                    'gender': gender,
                    'date_of_birth': datetime.date(rng.randint(1975, 1998), rng.randint(1, 12), rng.randint(1, 28)),
                    'joining_date': datetime.date(rng.randint(2018, 2025), rng.randint(1, 12), rng.randint(1, 28)),
                    'employment_type': 'PERMANENT',
                    'employment_status': 'ACTIVE',
                    'qualification': rng.choice(["M.Sc., B.Ed.", "M.A., B.Ed.", "M.Com., B.Ed.", "MCA", "B.P.Ed.", "M.Lib.", "CA"]),
                    'experience': f"{rng.randint(3, 18)} years",
                    'mobile_number': mobile,
                    'email': email,
                    'address': addr,
                    'emergency_contact_name': f"{pick_first_name('MALE', reg, rng)} {last_name}",
                    'emergency_contact_number': unique_gen.generate_mobile(),
                    'is_active': True
                }
            )
            staff_objects.append(staff_obj)
            if is_teach:
                teaching_staff.append(staff_obj)

        # Ensure teacher.8a and teacher.maths exist properly
        teacher_8a = User.objects.get(username="teacher.8a").staff_profile
        teacher_maths = User.objects.get(username="teacher.maths").staff_profile

        # Assign Class Teachers (24 sections)
        curr_sections = context['curr_sections']
        ay_curr = context['ay_curr']
        teaching_pool = [t for t in teaching_staff if t != teacher_8a]

        for s_idx, sec in enumerate(curr_sections):
            c_name = sec.academic_class.class_grade.name
            if c_name == "Class 8" and sec.name == "A":
                assigned_ct = teacher_8a
            else:
                assigned_ct = teaching_pool[s_idx % len(teaching_pool)]

            ClassTeacherAssignment.objects.get_or_create(
                academic_year=ay_curr,
                section=sec,
                defaults={'teacher': assigned_ct}
            )
            assigned_ct.user.groups.add(groups['Class Teacher'])

        # Subject Teacher Assignments (~120) & Timetables (~720 slots)
        # Subjects: MATH, SCI, ENG, HIN, GUJ, SST, COMP, PE, ART, etc.
        subjects_dict = context['subjects']
        teaching_periods = [p for p in context['periods'] if p.period_type == 'TEACHING']
        rooms = context['rooms']

        timetable_entries = []
        assignment_cache = {}

        # Ensure teacher_maths teaches maths across several classes
        math_subject = subjects_dict['MATH']

        for sec_idx, sec in enumerate(curr_sections):
            ac = sec.academic_class
            g_num = ac.class_grade.display_order
            assigned_room = rooms[sec_idx % len(rooms)]

            # Select core subjects for this class
            if g_num <= 10:
                subs = [subjects_dict[c] for c in ["MATH", "SCI", "ENG", "HIN", "GUJ", "SST", "COMP", "PE"]]
            else:
                subs = [subjects_dict[c] for c in ["ENG", "PE", "PHYS", "CHEM", "MATH", "COMP"]]

            # Map subjects to teachers
            for sub in subs:
                key = (ac.id, sec.id, sub.id)
                if key not in assignment_cache:
                    if sub == math_subject and g_num in [6, 7, 8, 9]:
                        assigned_t = teacher_maths
                    else:
                        t_idx = (sec_idx * 7 + sub.name.__hash__()) % len(teaching_staff)
                        assigned_t = teaching_staff[t_idx]

                    sta, _ = SubjectTeacherAssignment.objects.get_or_create(
                        academic_year=ay_curr,
                        academic_class=ac,
                        section=sec,
                        subject=sub,
                        defaults={'teacher': assigned_t}
                    )
                    assignment_cache[key] = assigned_t

            # Seed Timetable entries for 6 working days (Mon=0 to Sat=5), 5 teaching periods per day
            # Total slots = 24 sections * 6 days * 5 periods = 720 slots
            for day in range(6):
                for p_idx, period in enumerate(teaching_periods[:5]):
                    sub = subs[(day + p_idx) % len(subs)]
                    teacher = assignment_cache[(ac.id, sec.id, sub.id)]

                    entry = TimetableEntry(
                        academic_year=ay_curr,
                        academic_class=ac,
                        section=sec,
                        day_of_week=day,
                        period=period,
                        subject=sub,
                        teacher=teacher,
                        room=assigned_room,
                        remarks="Standard Class Schedule"
                    )
                    timetable_entries.append(entry)

        TimetableEntry.objects.bulk_create(timetable_entries, batch_size=1000)

        # Staff Leave Allocations (for all 50 staff for current year)
        LeaveType = apps.get_model('leaves', 'LeaveType')
        StaffLeaveAllocation = apps.get_model('leaves', 'StaffLeaveAllocation')
        all_lts = list(LeaveType.objects.all())
        allocations = []
        for st in staff_objects:
            for lt in all_lts:
                allocations.append(StaffLeaveAllocation(
                    staff=st,
                    leave_type=lt,
                    academic_year=ay_curr,
                    allocated_days=lt.annual_quota,
                    carried_forward_days=0,
                    notes="Annual quota allocation"
                ))
        StaffLeaveAllocation.objects.bulk_create(allocations, batch_size=1000)

    stdout.write(f"Staff ({len(staff_objects)}), teacher assignments, and {len(timetable_entries)} timetable slots created.")
    return {
        'staff_objects': staff_objects,
        'teaching_staff': teaching_staff,
        'teacher_8a': teacher_8a,
        'teacher_maths': teacher_maths,
        'groups': groups
    }
