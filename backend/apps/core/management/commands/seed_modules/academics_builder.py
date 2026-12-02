"""
Step 2: Core reference, school settings, academics, periods, holidays, and leave types.
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

def seed_settings_and_academics(rng, stdout):
    stdout.write("Seeding school settings, academic years, classes, and subjects...")
    with transaction.atomic():
        # School profile (singleton)
        SchoolProfile = apps.get_model('school_settings', 'SchoolProfile')
        school = SchoolProfile.objects.first()
        if school:
            school.name = "Demo Public School"
            school.address = "101, Knowledge Park, SG Highway, Ahmedabad, Gujarat 380054"
            school.contact_number = "+91-79-26801234"
            school.email = "info@demopublicschool.org"
            school.website = "https://www.demopublicschool.org"
            school.description = "Premier CBSE English Medium School committed to holistic education and excellence."
            school.save()
        else:
            school = SchoolProfile.objects.create(
                name="Demo Public School",
                address="101, Knowledge Park, SG Highway, Ahmedabad, Gujarat 380054",
                contact_number="+91-79-26801234",
                email="info@demopublicschool.org",
                website="https://www.demopublicschool.org",
                description="Premier CBSE English Medium School committed to holistic education and excellence."
            )

        # Working days (Monday to Saturday are working, Sunday is not)
        WorkingDay = apps.get_model('school_settings', 'WorkingDay')
        for day_num in range(7):
            is_work = (day_num != 6) # 6 is Sunday
            WorkingDay.objects.update_or_create(
                day=day_num,
                defaults={'is_working_day': is_work}
            )

        # Academic Years (2025-26 and 2026-27)
        AcademicYear = apps.get_model('academics', 'AcademicYear')
        ay_prev, _ = AcademicYear.objects.get_or_create(
            name="2025-2026",
            defaults={
                'start_date': datetime.date(2025, 4, 1),
                'end_date': datetime.date(2026, 3, 31),
                'is_active': False
            }
        )
        ay_curr, _ = AcademicYear.objects.get_or_create(
            name="2026-2027",
            defaults={
                'start_date': datetime.date(2026, 4, 1),
                'end_date': datetime.date(2027, 3, 31),
                'is_active': True
            }
        )

        # Terms for current year
        AcademicTerm = apps.get_model('academics', 'AcademicTerm')
        term1, _ = AcademicTerm.objects.get_or_create(
            academic_year=ay_curr,
            name="Term 1",
            defaults={
                'start_date': datetime.date(2026, 4, 1),
                'end_date': datetime.date(2026, 9, 30),
                'display_order': 1
            }
        )
        term2, _ = AcademicTerm.objects.get_or_create(
            academic_year=ay_curr,
            name="Term 2",
            defaults={
                'start_date': datetime.date(2026, 10, 1),
                'end_date': datetime.date(2027, 3, 31),
                'display_order': 2
            }
        )

        # Class Grades 1 to 12
        ClassGrade = apps.get_model('academics', 'ClassGrade')
        grade_objs = []
        for i in range(1, 13):
            cg, _ = ClassGrade.objects.get_or_create(
                name=f"Class {i}",
                defaults={'display_order': i, 'is_active': True}
            )
            grade_objs.append(cg)

        # Academic Classes (12 for current year, 12 for previous year)
        AcademicClass = apps.get_model('academics', 'AcademicClass')
        Section = apps.get_model('academics', 'Section')
        curr_classes = []
        prev_classes = []
        curr_sections = []
        prev_sections = []

        for cg in grade_objs:
            # Prev year
            ac_prev, _ = AcademicClass.objects.get_or_create(
                academic_year=ay_prev,
                class_grade=cg
            )
            prev_classes.append(ac_prev)
            for sec_name in ['A', 'B']:
                s, _ = Section.objects.get_or_create(academic_class=ac_prev, name=sec_name)
                prev_sections.append(s)

            # Curr year
            ac_curr, _ = AcademicClass.objects.get_or_create(
                academic_year=ay_curr,
                class_grade=cg
            )
            curr_classes.append(ac_curr)
            for sec_name in ['A', 'B']:
                s, _ = Section.objects.get_or_create(academic_class=ac_curr, name=sec_name)
                curr_sections.append(s)

        # Subjects
        Subject = apps.get_model('academics', 'Subject')
        subject_defs = [
            ("Mathematics", "MATH", "Mathematics curriculum"),
            ("Science", "SCI", "General Science"),
            ("English", "ENG", "English Language and Literature"),
            ("Hindi", "HIN", "Hindi Language and Literature"),
            ("Gujarati", "GUJ", "Gujarati Regional Language"),
            ("Social Science", "SST", "History, Civics, Geography"),
            ("Computer", "COMP", "Computer Science & IT"),
            ("Physical Education", "PE", "Health, Sports & Physical Education"),
            ("Art", "ART", "Drawing, Painting & Crafts"),
            ("Physics", "PHYS", "Higher Secondary Physics"),
            ("Chemistry", "CHEM", "Higher Secondary Chemistry"),
            ("Biology", "BIO", "Higher Secondary Biology"),
            ("Accountancy", "ACCT", "Commerce & Accountancy"),
            ("Economics", "ECON", "Economics and Indian Economy"),
            ("Business Studies", "BST", "Commerce Principles & Business Studies")
        ]
        subjects = {}
        for name, code, desc in subject_defs:
            sub, _ = Subject.objects.get_or_create(
                code=code,
                defaults={'name': name, 'description': desc, 'is_active': True}
            )
            subjects[code] = sub

        # ClassSubjects mapping
        ClassSubject = apps.get_model('academics', 'ClassSubject')
        for ac in curr_classes + prev_classes:
            g_num = ac.class_grade.display_order
            order = 1
            if g_num <= 10:
                core_codes = ["MATH", "SCI", "ENG", "HIN", "GUJ", "SST", "COMP", "PE", "ART"]
                for code in core_codes:
                    ClassSubject.objects.get_or_create(
                        academic_class=ac,
                        subject=subjects[code],
                        defaults={'subject_type': 'CORE', 'display_order': order, 'is_active': True}
                    )
                    order += 1
            else:
                # Classes 11 and 12: common core + stream subjects
                # Science stream: PHYS, CHEM, MATH, BIO, ENG, COMP, PE
                # Commerce stream: ACCT, BST, ECON, MATH, ENG, PE
                senior_codes = ["ENG", "PE", "PHYS", "CHEM", "MATH", "BIO", "ACCT", "BST", "ECON", "COMP"]
                for code in senior_codes:
                    is_core = code in ["ENG", "PE"]
                    ClassSubject.objects.get_or_create(
                        academic_class=ac,
                        subject=subjects[code],
                        defaults={
                            'subject_type': 'CORE' if is_core else 'ELECTIVE',
                            'display_order': order,
                            'is_active': True
                        }
                    )
                    order += 1

        # Period Structures & Periods (7 periods per day)
        PeriodStructure = apps.get_model('timetables', 'PeriodStructure')
        Period = apps.get_model('timetables', 'Period')
        p_struct, _ = PeriodStructure.objects.get_or_create(
            name="Regular School Day Structure",
            academic_year=ay_curr,
            defaults={'is_default': True, 'is_active': True}
        )
        p_struct.applicable_classes.set(curr_classes)

        period_times = [
            (1, "Period 1", "TEACHING", datetime.time(8, 0), datetime.time(8, 45)),
            (2, "Period 2", "TEACHING", datetime.time(8, 45), datetime.time(9, 30)),
            (3, "Period 3", "TEACHING", datetime.time(9, 30), datetime.time(10, 15)),
            (4, "Morning Recess", "BREAK", datetime.time(10, 15), datetime.time(10, 35)),
            (5, "Period 4", "TEACHING", datetime.time(10, 35), datetime.time(11, 20)),
            (6, "Period 5", "TEACHING", datetime.time(11, 20), datetime.time(12, 5)),
            (7, "Lunch Break", "LUNCH", datetime.time(12, 5), datetime.time(12, 45)),
            (8, "Period 6", "TEACHING", datetime.time(12, 45), datetime.time(13, 30)),
            (9, "Period 7", "TEACHING", datetime.time(13, 30), datetime.time(14, 15)),
        ]
        periods = []
        for num, name, ptype, start, end in period_times:
            p, _ = Period.objects.get_or_create(
                period_structure=p_struct,
                period_number=num,
                defaults={
                    'name': name,
                    'period_type': ptype,
                    'start_time': start,
                    'end_time': end,
                    'is_active': True
                }
            )
            periods.append(p)

        # Rooms
        Room = apps.get_model('timetables', 'Room')
        rooms = []
        for i in range(1, 31):
            r_name = f"Room {100 + i}"
            rm, _ = Room.objects.get_or_create(
                name=r_name,
                defaults={'description': f"Classroom {r_name}", 'capacity': 40, 'is_active': True}
            )
            rooms.append(rm)

        # Holidays (~20 entries across both years)
        HolidayCategory = apps.get_model('holidays', 'HolidayCategory')
        cat_national, _ = HolidayCategory.objects.get_or_create(code='NATIONAL', defaults={'name': 'National', 'is_active': True})
        cat_festival, _ = HolidayCategory.objects.get_or_create(code='FESTIVAL', defaults={'name': 'Festival', 'is_active': True})
        cat_vacation, _ = HolidayCategory.objects.get_or_create(code='VACATION', defaults={'name': 'Vacation', 'is_active': True})

        Holiday = apps.get_model('holidays', 'Holiday')
        holidays_data = [
            # 2025-26
            ("Independence Day 2025", cat_national, ay_prev, datetime.date(2025, 8, 15), datetime.date(2025, 8, 15)),
            ("Raksha Bandhan 2025", cat_festival, ay_prev, datetime.date(2025, 8, 9), datetime.date(2025, 8, 9)),
            ("Janmashtami 2025", cat_festival, ay_prev, datetime.date(2025, 8, 16), datetime.date(2025, 8, 16)),
            ("Gandhi Jayanti 2025", cat_national, ay_prev, datetime.date(2025, 10, 2), datetime.date(2025, 10, 2)),
            ("Diwali Vacation 2025", cat_vacation, ay_prev, datetime.date(2025, 10, 20), datetime.date(2025, 11, 2)),
            ("Republic Day 2026", cat_national, ay_prev, datetime.date(2026, 1, 26), datetime.date(2026, 1, 26)),
            ("Maha Shivratri 2026", cat_festival, ay_prev, datetime.date(2026, 2, 15), datetime.date(2026, 2, 15)),
            ("Holi 2026", cat_festival, ay_prev, datetime.date(2026, 3, 4), datetime.date(2026, 3, 4)),
            # 2026-27
            ("Dr. Ambedkar Jayanti", cat_national, ay_curr, datetime.date(2026, 4, 14), datetime.date(2026, 4, 14)),
            ("Summer Vacation 2026", cat_vacation, ay_curr, datetime.date(2026, 5, 1), datetime.date(2026, 6, 7)),
            ("Rath Yatra 2026", cat_festival, ay_curr, datetime.date(2026, 6, 16), datetime.date(2026, 6, 16)),
            ("Muharram 2026", cat_festival, ay_curr, datetime.date(2026, 6, 26), datetime.date(2026, 6, 26)),
            ("Independence Day 2026", cat_national, ay_curr, datetime.date(2026, 8, 15), datetime.date(2026, 8, 15)),
            ("Raksha Bandhan 2026", cat_festival, ay_curr, datetime.date(2026, 8, 28), datetime.date(2026, 8, 28)),
            ("Janmashtami 2026", cat_festival, ay_curr, datetime.date(2026, 9, 4), datetime.date(2026, 9, 4)),
            ("Gandhi Jayanti 2026", cat_national, ay_curr, datetime.date(2026, 10, 2), datetime.date(2026, 10, 2)),
            ("Dussehra 2026", cat_festival, ay_curr, datetime.date(2026, 10, 20), datetime.date(2026, 10, 20)),
            ("Diwali Vacation 2026", cat_vacation, ay_curr, datetime.date(2026, 11, 6), datetime.date(2026, 11, 20)),
            ("Guru Nanak Jayanti 2026", cat_festival, ay_curr, datetime.date(2026, 11, 24), datetime.date(2026, 11, 24)),
            ("Christmas 2026", cat_festival, ay_curr, datetime.date(2026, 12, 25), datetime.date(2026, 12, 25)),
            ("Makar Sankranti 2027", cat_festival, ay_curr, datetime.date(2027, 1, 14), datetime.date(2027, 1, 15)),
            ("Republic Day 2027", cat_national, ay_curr, datetime.date(2027, 1, 26), datetime.date(2027, 1, 26)),
            ("Holi 2027", cat_festival, ay_curr, datetime.date(2027, 3, 23), datetime.date(2027, 3, 23)),
        ]
        for h_name, h_cat, h_ay, h_start, h_end in holidays_data:
            Holiday.objects.get_or_create(
                name=h_name,
                academic_year=h_ay,
                defaults={
                    'category': h_cat,
                    'start_date': h_start,
                    'end_date': h_end,
                    'description': f"Official school holiday for {h_name}",
                    'is_active': True
                }
            )

        # Leave types (ensure standard 6 exist)
        LeaveType = apps.get_model('leaves', 'LeaveType')
        leave_types_data = [
            ("Casual Leave", "CL", 12, True, True),
            ("Earned Leave", "EL", 15, True, True),
            ("Sick Leave", "SL", 10, True, True),
            ("Maternity Leave", "ML", 180, True, False),
            ("Emergency Leave", "EML", 5, True, False),
            ("Unpaid Leave", "LWP", 30, False, False),
        ]
        for lt_name, lt_code, lt_quota, lt_paid, lt_half in leave_types_data:
            LeaveType.objects.get_or_create(
                code=lt_code,
                defaults={
                    'name': lt_name,
                    'description': f"{lt_name} for school employees",
                    'is_paid': lt_paid,
                    'is_active': True,
                    'annual_quota': lt_quota,
                    'is_half_day_allowed': lt_half,
                    'is_carry_forward_enabled': (lt_code == 'EL')
                }
            )

        # Grade Scheme per class for current year
        admin_user = User.objects.get(username="admin")
        GradeScheme = apps.get_model('exams', 'GradeScheme')
        GradeSchemeEntry = apps.get_model('exams', 'GradeSchemeEntry')
        for ac in curr_classes:
            gs, _ = GradeScheme.objects.get_or_create(
                academic_year=ay_curr,
                class_obj=ac,
                defaults={
                    'name': f"CBSE 9-Point Grading Scheme - {ac.class_grade.name}",
                    'is_active': True,
                    'version': 1,
                    'show_grades': True,
                    'show_percentage': True,
                    'created_by': admin_user
                }
            )
            # Entries
            entries_data = [
                ("A1", "Top 1/8th of passed candidates", 91.0, 1),
                ("A2", "Next 1/8th", 81.0, 2),
                ("B1", "Next 1/8th", 71.0, 3),
                ("B2", "Next 1/8th", 61.0, 4),
                ("C1", "Next 1/8th", 51.0, 5),
                ("C2", "Next 1/8th", 41.0, 6),
                ("D", "Pass Marks", 33.0, 7),
                ("E", "Needs Improvement / Essential Repeat", 0.0, 8),
            ]
            for letter, desc, min_pct, ord_val in entries_data:
                GradeSchemeEntry.objects.get_or_create(
                    grade_scheme=gs,
                    grade_letter=letter,
                    defaults={'description_label': desc, 'min_percentage': min_pct, 'order': ord_val}
                )

    stdout.write("Academic foundation, settings, periods, holidays, and schemes seeded successfully.")
    return {
        'ay_curr': ay_curr,
        'ay_prev': ay_prev,
        'curr_classes': curr_classes,
        'prev_classes': prev_classes,
        'curr_sections': curr_sections,
        'prev_sections': prev_sections,
        'subjects': subjects,
        'periods': periods,
        'rooms': rooms,
        'term1': term1,
        'term2': term2
    }
