import datetime
import uuid
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, AcademicClass, Section, ClassGrade
from academics.services import create_academic_year
from school_settings.models import RollNumberConfig
from school_settings.services import get_or_create_roll_number_config
from students.models import Student, StudentEnrolment
from students.services import create_student_with_enrolment, create_student_enrolment
from promotions.models import PromotionTransition, StudentPromotionDecision, PromotionDecisionHistory
from promotions.services import (
    create_destination_academic_year,
    get_or_create_promotion_transition,
    save_student_promotion_decisions,
    get_class_promotion_summary,
    confirm_class_promotion,
    change_finalized_promotion_decision,
    preview_roll_number_reshuffle,
    confirm_roll_number_reshuffle,
)

User = get_user_model()


@pytest.fixture
def school_admin_user():
    user = User.objects.create_user(
        username='school_admin',
        email='admin@school.com',
        password='Password123!',
        first_name='Admin',
        last_name='User'
    )
    admin_group, _ = Group.objects.get_or_create(name='School Admin')
    user.groups.add(admin_group)
    return user


@pytest.fixture
def teacher_user():
    user = User.objects.create_user(
        username='teacher1',
        email='teacher@school.com',
        password='Password123!',
        first_name='Teacher',
        last_name='User'
    )
    teacher_group, _ = Group.objects.get_or_create(name='Teacher')
    user.groups.add(teacher_group)
    return user


@pytest.fixture
def superuser():
    return User.objects.create_superuser(
        username='superuser',
        email='super@school.com',
        password='Password123!'
    )


@pytest.fixture
def academic_setup():
    # Source Academic Year (2025-2026)
    year_2025 = create_academic_year(
        name="2025-2026",
        start_date=datetime.date(2025, 6, 1),
        end_date=datetime.date(2026, 4, 30),
        is_active=True
    )
    # Destination Academic Year (2026-2027)
    year_2026 = create_academic_year(
        name="2026-2027",
        start_date=datetime.date(2026, 6, 1),
        end_date=datetime.date(2027, 4, 30),
        is_active=False
    )

    # Class Grades
    grade_9 = ClassGrade.objects.create(name="Grade 9", display_order=9)
    grade_10 = ClassGrade.objects.create(name="Grade 10", display_order=10)

    # Academic Classes in 2025-2026
    class_9_2025 = AcademicClass.objects.create(academic_year=year_2025, class_grade=grade_9)
    sec_9a_2025 = Section.objects.create(academic_class=class_9_2025, name="A")

    # Academic Classes in 2026-2027
    class_9_2026 = AcademicClass.objects.create(academic_year=year_2026, class_grade=grade_9)
    sec_9a_2026 = Section.objects.create(academic_class=class_9_2026, name="A")

    class_10_2026 = AcademicClass.objects.create(academic_year=year_2026, class_grade=grade_10)
    sec_10a_2026 = Section.objects.create(academic_class=class_10_2026, name="A")

    # Students & Enrolments in 2025-2026
    s1, enr1 = create_student_with_enrolment(
        student_data={
            'admission_number': "ADM-001",
            'first_name': "Alice",
            'last_name': "Zeta",
            'date_of_birth': datetime.date(2010, 1, 1),
            'gender': Student.GenderChoices.FEMALE
        },
        enrolment_data={
            'academic_year': year_2025,
            'academic_class': class_9_2025,
            'section': sec_9a_2025,
            'roll_number': "1"
        }
    )

    s2, enr2 = create_student_with_enrolment(
        student_data={
            'admission_number': "ADM-002",
            'first_name': "Bob",
            'last_name': "Alpha",
            'date_of_birth': datetime.date(2010, 2, 2),
            'gender': Student.GenderChoices.MALE
        },
        enrolment_data={
            'academic_year': year_2025,
            'academic_class': class_9_2025,
            'section': sec_9a_2025,
            'roll_number': "2"
        }
    )

    s3, enr3 = create_student_with_enrolment(
        student_data={
            'admission_number': "ADM-003",
            'first_name': "Charlie",
            'last_name': "Beta",
            'date_of_birth': datetime.date(2010, 3, 3),
            'gender': Student.GenderChoices.MALE
        },
        enrolment_data={
            'academic_year': year_2025,
            'academic_class': class_9_2025,
            'section': sec_9a_2025,
            'roll_number': "3"
        }
    )

    return {
        'year_2025': year_2025,
        'year_2026': year_2026,
        'grade_9': grade_9,
        'grade_10': grade_10,
        'class_9_2025': class_9_2025,
        'sec_9a_2025': sec_9a_2025,
        'class_9_2026': class_9_2026,
        'sec_9a_2026': sec_9a_2026,
        'class_10_2026': class_10_2026,
        'sec_10a_2026': sec_10a_2026,
        'students': [s1, s2, s3],
        'enrolments': [enr1, enr2, enr3],
    }


@pytest.mark.django_db
class TestPromotionServices:

    def test_create_destination_academic_year_remains_inactive(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        new_year = create_destination_academic_year(
            source_academic_year_id=year_2025.id,
            name="2027-2028",
            start_date=datetime.date(2027, 6, 1),
            end_date=datetime.date(2028, 4, 30),
            user=school_admin_user
        )
        assert new_year.name == "2027-2028"
        assert new_year.is_active is False

    def test_create_destination_academic_year_chronological_validation(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        with pytest.raises(ValidationError):
            create_destination_academic_year(
                source_academic_year_id=year_2025.id,
                name="2024-2025",
                start_date=datetime.date(2024, 6, 1),
                end_date=datetime.date(2025, 4, 30),
                user=school_admin_user
            )

    def test_transition_creation_and_student_sync(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        assert transition.status == PromotionTransition.TransitionStatus.IN_PROGRESS
        decisions = StudentPromotionDecision.objects.filter(transition=transition)
        assert decisions.count() == 3
        for d in decisions:
            assert d.decision == StudentPromotionDecision.DecisionChoices.PENDING
            assert d.is_finalized is False

    def test_save_and_confirm_class_promotion(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        class_10_2026 = academic_setup['class_10_2026']
        sec_10a_2026 = academic_setup['sec_10a_2026']
        class_9_2026 = academic_setup['class_9_2026']
        sec_9a_2026 = academic_setup['sec_9a_2026']
        students = academic_setup['students']

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        # Decide: Student 1 PROMOTED, Student 2 RETAINED, Student 3 WITHDRAWN
        decisions_data = [
            {
                'student_id': students[0].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            },
            {
                'student_id': students[1].id,
                'decision': StudentPromotionDecision.DecisionChoices.RETAINED,
                'destination_class_id': class_9_2026.id,
                'destination_section_id': sec_9a_2026.id,
                'reason': "Needs reinforcement in mathematics",
            },
            {
                'student_id': students[2].id,
                'decision': StudentPromotionDecision.DecisionChoices.WITHDRAWN,
                'reason': "Family relocating out of country",
            }
        ]

        save_student_promotion_decisions(
            transition_id=transition.id,
            decisions_data=decisions_data,
            user=school_admin_user
        )

        # Confirm promotion for class 9
        summary = get_class_promotion_summary(transition_id=transition.id, academic_class_id=class_9_2025.id)
        assert summary['can_confirm'] is True

        result = confirm_class_promotion(
            transition_id=transition.id,
            academic_class_id=class_9_2025.id,
            user=school_admin_user
        )
        assert result['confirmed_count'] == 3

        # Verify Student 1 destination enrolment
        enr_s1_dest = StudentEnrolment.objects.get(student=students[0], academic_year=year_2026)
        assert enr_s1_dest.academic_class == class_10_2026
        assert enr_s1_dest.status == StudentEnrolment.EnrolmentStatus.ACTIVE

        # Source enrolment for S1 must be PROMOTED
        enr_s1_src = StudentEnrolment.objects.get(student=students[0], academic_year=year_2025)
        assert enr_s1_src.status == StudentEnrolment.EnrolmentStatus.PROMOTED

        # Verify Student 2 source enrolment is DETAINED
        enr_s2_src = StudentEnrolment.objects.get(student=students[1], academic_year=year_2025)
        assert enr_s2_src.status == StudentEnrolment.EnrolmentStatus.DETAINED

        # Verify Student 3 source enrolment is WITHDRAWN and student status is INACTIVE
        enr_s3_src = StudentEnrolment.objects.get(student=students[2], academic_year=year_2025)
        assert enr_s3_src.status == StudentEnrolment.EnrolmentStatus.WITHDRAWN
        students[2].refresh_from_db()
        assert students[2].status == Student.StatusChoices.INACTIVE

        # Check immutable history entries
        histories = PromotionDecisionHistory.objects.filter(student__in=students)
        assert histories.count() == 3

    def test_post_promotion_decision_change(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        class_10_2026 = academic_setup['class_10_2026']
        sec_10a_2026 = academic_setup['sec_10a_2026']
        students = academic_setup['students']

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        decisions_data = [
            {
                'student_id': students[0].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            },
            {
                'student_id': students[1].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            },
            {
                'student_id': students[2].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            }
        ]
        save_student_promotion_decisions(transition_id=transition.id, decisions_data=decisions_data, user=school_admin_user)
        confirm_class_promotion(transition_id=transition.id, academic_class_id=class_9_2025.id, user=school_admin_user)

        # Now change student 1 from PROMOTED to TRANSFERRED_OUT
        d1 = StudentPromotionDecision.objects.get(transition=transition, student=students[0])
        change_finalized_promotion_decision(
            decision_id=d1.id,
            new_decision=StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT,
            reason="Parent requested transfer certificate unexpectedly",
            user=school_admin_user
        )

        d1.refresh_from_db()
        assert d1.decision == StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT
        assert d1.destination_enrolment is None

        # Verify destination enrolment was deleted or cancelled
        assert not StudentEnrolment.objects.filter(student=students[0], academic_year=year_2026).exists()

        # Check history contains both INITIAL_CONFIRMATION and POST_PROMOTION_CHANGE
        hist_records = PromotionDecisionHistory.objects.filter(student=students[0]).order_by('created_at')
        assert hist_records.count() == 2
        assert hist_records.last().action_type == PromotionDecisionHistory.ActionType.POST_PROMOTION_CHANGE
        assert hist_records.last().new_decision == StudentPromotionDecision.DecisionChoices.TRANSFERRED_OUT

    def test_roll_number_reshuffle(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        class_10_2026 = academic_setup['class_10_2026']
        sec_10a_2026 = academic_setup['sec_10a_2026']
        students = academic_setup['students']

        # Ensure RollNumberConfig is LAST_NAME sort
        config = get_or_create_roll_number_config()
        config.sort_by = RollNumberConfig.SortByChoices.LAST_NAME
        config.save()

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        decisions_data = [
            {'student_id': s.id, 'decision': 'PROMOTED', 'destination_class_id': class_10_2026.id, 'destination_section_id': sec_10a_2026.id}
            for s in students
        ]
        save_student_promotion_decisions(transition_id=transition.id, decisions_data=decisions_data, user=school_admin_user)
        confirm_class_promotion(transition_id=transition.id, academic_class_id=class_9_2025.id, user=school_admin_user)

        # Students last names:
        # s1: Zeta, s2: Alpha, s3: Beta
        # When sorted by LAST_NAME:
        # 1. Bob Alpha (s2) -> 1
        # 2. Charlie Beta (s3) -> 2
        # 3. Alice Zeta (s1) -> 3
        preview = preview_roll_number_reshuffle(academic_class_id=class_10_2026.id, section_id=sec_10a_2026.id)
        assert len(preview['preview']) == 3
        assert preview['preview'][0]['student_name'] == "Bob Alpha"
        assert preview['preview'][0]['proposed_roll_number'] == "1"
        assert preview['preview'][1]['student_name'] == "Charlie Beta"
        assert preview['preview'][1]['proposed_roll_number'] == "2"
        assert preview['preview'][2]['student_name'] == "Alice Zeta"
        assert preview['preview'][2]['proposed_roll_number'] == "3"

        # Confirm reshuffle
        res = confirm_roll_number_reshuffle(
            academic_class_id=class_10_2026.id,
            section_id=sec_10a_2026.id,
            user=school_admin_user
        )
        assert res['total_students'] == 3

        # Verify database enrolments have new roll numbers
        enr_s2 = StudentEnrolment.objects.get(student=students[1], academic_year=year_2026)
        assert enr_s2.roll_number == "1"
        enr_s1 = StudentEnrolment.objects.get(student=students[0], academic_year=year_2026)
        assert enr_s1.roll_number == "3"

    def test_section_level_bulk_save_validation(self, academic_setup, school_admin_user):
        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        sec_9a_2025 = academic_setup['sec_9a_2025']
        class_10_2026 = academic_setup['class_10_2026']
        sec_10a_2026 = academic_setup['sec_10a_2026']
        students = academic_setup['students']

        # Create Section B in Grade 9 (2025-2026) with student 4
        sec_9b_2025 = Section.objects.create(academic_class=class_9_2025, name="B")
        s4, enr4 = create_student_with_enrolment(
            student_data={
                'admission_number': "ADM-004",
                'first_name': "David",
                'last_name': "Delta",
                'date_of_birth': datetime.date(2010, 4, 4),
                'gender': Student.GenderChoices.MALE
            },
            enrolment_data={
                'academic_year': year_2025,
                'academic_class': class_9_2025,
                'section': sec_9b_2025,
                'roll_number': "1"
            }
        )

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        # 1. Successful save when all students match expected_section_id (Section A)
        valid_batch = [
            {
                'student_id': students[0].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            },
            {
                'student_id': students[1].id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            }
        ]
        saved = save_student_promotion_decisions(
            transition_id=transition.id,
            decisions_data=valid_batch,
            expected_academic_year_id=year_2025.id,
            expected_academic_class_id=class_9_2025.id,
            expected_section_id=sec_9a_2025.id,
            user=school_admin_user
        )
        assert len(saved) == 2

        # 2. Saving fails when student belongs to Section B but expected_section_id is Section A
        invalid_batch = [
            {
                'student_id': s4.id,
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            }
        ]
        with pytest.raises(ValidationError) as exc_info:
            save_student_promotion_decisions(
                transition_id=transition.id,
                decisions_data=invalid_batch,
                expected_academic_year_id=year_2025.id,
                expected_section_id=sec_9a_2025.id,
                user=school_admin_user
            )
        assert "does not belong to the selected section" in str(exc_info.value) or "belongs to section 'B'" in str(exc_info.value)

        # 3. Saving fails when academic_year_id does not match source enrolment
        with pytest.raises(ValidationError) as exc_info:
            save_student_promotion_decisions(
                transition_id=transition.id,
                decisions_data=valid_batch,
                expected_academic_year_id=year_2026.id, # Wrong year
                user=school_admin_user
            )
        assert "not the selected academic year" in str(exc_info.value)

        # 4. Item-level source_section_id mismatch
        item_mismatch_batch = [
            {
                'student_id': students[0].id, # in Section A
                'source_section_id': sec_9b_2025.id, # expects Section B
                'decision': StudentPromotionDecision.DecisionChoices.PROMOTED,
                'destination_class_id': class_10_2026.id,
                'destination_section_id': sec_10a_2026.id,
            }
        ]
        with pytest.raises(ValidationError) as exc_info:
            save_student_promotion_decisions(
                transition_id=transition.id,
                decisions_data=item_mismatch_batch,
                user=school_admin_user
            )
        assert "does not belong to requested section" in str(exc_info.value)


@pytest.mark.django_db
class TestPromotionAPIsAndRBAC:

    def test_unauthenticated_request_rejected(self):
        client = APIClient()
        url = reverse('promotions:transition-list-create')
        response = client.get(url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    def test_teacher_forbidden(self, teacher_user):
        client = APIClient()
        client.force_authenticate(user=teacher_user)
        url = reverse('promotions:transition-list-create')
        response = client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_superuser_forbidden_in_erp(self, superuser):
        client = APIClient()
        client.force_authenticate(user=superuser)
        url = reverse('promotions:transition-list-create')
        response = client.get(url)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_school_admin_allowed_full_lifecycle(self, academic_setup, school_admin_user):
        client = APIClient()
        client.force_authenticate(user=school_admin_user)

        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']

        # 1. Create Transition
        url = reverse('promotions:transition-list-create')
        response = client.post(url, {
            'source_academic_year_id': str(year_2025.id),
            'destination_academic_year_id': str(year_2026.id)
        }, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        transition_id = response.data['id']

        # 2. Get Progress
        progress_url = reverse('promotions:transition-progress', kwargs={'pk': transition_id})
        prog_res = client.get(progress_url)
        assert prog_res.status_code == status.HTTP_200_OK
        assert len(prog_res.data) >= 1

        # 3. Get Decisions
        decisions_url = reverse('promotions:transition-decisions', kwargs={'pk': transition_id})
        dec_res = client.get(decisions_url)
        assert dec_res.status_code == status.HTTP_200_OK
        assert dec_res.data['count'] == 3

        # 4. History List
        history_url = reverse('promotions:history-list')
        hist_res = client.get(history_url)
        assert hist_res.status_code == status.HTTP_200_OK

    def test_section_level_filtering_and_save_api_validation(self, academic_setup, school_admin_user):
        client = APIClient()
        client.force_authenticate(user=school_admin_user)

        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        sec_9a_2025 = academic_setup['sec_9a_2025']
        class_10_2026 = academic_setup['class_10_2026']
        sec_10a_2026 = academic_setup['sec_10a_2026']
        students = academic_setup['students']

        # Add section B with student 4
        sec_9b_2025 = Section.objects.create(academic_class=class_9_2025, name="B")
        s4, enr4 = create_student_with_enrolment(
            student_data={
                'admission_number': "ADM-005",
                'first_name': "Eve",
                'last_name': "Epsilon",
                'date_of_birth': datetime.date(2010, 5, 5),
                'gender': Student.GenderChoices.FEMALE
            },
            enrolment_data={
                'academic_year': year_2025,
                'academic_class': class_9_2025,
                'section': sec_9b_2025,
                'roll_number': "1"
            }
        )

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        decisions_url = reverse('promotions:transition-decisions', kwargs={'pk': transition.id})

        # 1. Filter decisions by section A: returns 3
        res_sec_a = client.get(decisions_url, {'section': str(sec_9a_2025.id)})
        assert res_sec_a.status_code == status.HTTP_200_OK
        assert res_sec_a.data['count'] == 3

        # 2. Filter decisions by section B: returns 1
        res_sec_b = client.get(decisions_url, {'section': str(sec_9b_2025.id)})
        assert res_sec_b.status_code == status.HTTP_200_OK
        assert res_sec_b.data['count'] == 1
        assert res_sec_b.data['results'][0]['student_name'] == "Eve Epsilon"

        # 3. Filter decisions by academic_year
        res_year = client.get(decisions_url, {'academic_year': str(year_2025.id)})
        assert res_year.status_code == status.HTTP_200_OK
        assert res_year.data['count'] == 4

        # 4. API Save Decisions with section_id validation - Success case
        save_url = reverse('promotions:transition-save-decisions', kwargs={'pk': transition.id})
        payload_valid = {
            'academic_year_id': str(year_2025.id),
            'academic_class_id': str(class_9_2025.id),
            'section_id': str(sec_9a_2025.id),
            'decisions': [
                {
                    'student_id': str(students[0].id),
                    'decision': 'PROMOTED',
                    'destination_class_id': str(class_10_2026.id),
                    'destination_section_id': str(sec_10a_2026.id),
                    'source_section_id': str(sec_9a_2025.id),
                }
            ]
        }
        res_save = client.post(save_url, payload_valid, format='json')
        assert res_save.status_code == status.HTTP_200_OK

        # 5. API Save Decisions with section_id validation - Failure case (mismatching student)
        payload_invalid = {
            'academic_year_id': str(year_2025.id),
            'academic_class_id': str(class_9_2025.id),
            'section_id': str(sec_9a_2025.id), # Claims Section A
            'decisions': [
                {
                    'student_id': str(s4.id), # Student is in Section B!
                    'decision': 'PROMOTED',
                    'destination_class_id': str(class_10_2026.id),
                    'destination_section_id': str(sec_10a_2026.id),
                }
            ]
        }
        res_save_err = client.post(save_url, payload_invalid, format='json')
        assert res_save_err.status_code == status.HTTP_400_BAD_REQUEST

    def test_graduate_class_to_alumni_api(self, academic_setup, school_admin_user):
        client = APIClient()
        client.force_authenticate(user=school_admin_user)

        year_2025 = academic_setup['year_2025']
        year_2026 = academic_setup['year_2026']
        class_9_2025 = academic_setup['class_9_2025']
        students = academic_setup['students']

        transition = get_or_create_promotion_transition(
            source_academic_year_id=year_2025.id,
            destination_academic_year_id=year_2026.id,
            user=school_admin_user
        )

        grad_url = reverse('promotions:transition-graduate-class', kwargs={'pk': transition.id})
        response = client.post(grad_url, {
            'academic_class_id': str(class_9_2025.id),
            'batch_name': 'Class 9 Graduating Batch 2025'
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert data['graduated_count'] == 3
        assert data['batch_name'] == 'Class 9 Graduating Batch 2025'

        # Verify students and enrolments
        from alumni.models import PassingOutBatch, AlumniProfile
        batch = PassingOutBatch.objects.get(name='Class 9 Graduating Batch 2025')
        assert batch.graduating_class == class_9_2025
        assert batch.graduating_academic_year == year_2025

        for s in students:
            s.refresh_from_db()
            assert s.status == Student.StatusChoices.LEFT
            assert AlumniProfile.objects.filter(student=s, batch=batch).exists()
            enr = StudentEnrolment.objects.get(student=s, academic_class=class_9_2025)
            assert enr.status == StudentEnrolment.EnrolmentStatus.COMPLETED

            dec = StudentPromotionDecision.objects.get(transition=transition, student=s)
            assert dec.decision == StudentPromotionDecision.DecisionChoices.GRADUATED
            assert dec.is_finalized is True
