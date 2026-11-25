import datetime
import json
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from academics.models import AcademicYear, ClassGrade, AcademicClass, Section
from activity_logs.models import ActivityLog, ModuleChoices
from parents.models import Family, Guardian
from students.models import Student, StudentEnrolment

from fees.models import (
    FeeHead,
    FeeStructure,
    Invoice,
    InvoiceStatus,
    ConcessionType,
    Payment,
    PaymentMethod,
    PaymentAttempt,
    PaymentAttemptStatus,
    Receipt,
)
from fees.providers import MockProvider, RazorpayProvider
from fees.services import (
    create_fee_head,
    delete_or_deactivate_fee_head,
    create_fee_structure,
    create_new_fee_structure_version,
    upsert_student_fee_override,
    generate_ledger_for_class,
    add_late_fee,
    apply_concession_to_invoice,
    apply_waiver,
    record_manual_payment,
    initiate_online_payment,
    confirm_online_payment,
    process_payment_webhook,
)

User = get_user_model()


class FeeManagementModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin_group, _ = Group.objects.get_or_create(name='School Admin')
        self.principal_group, _ = Group.objects.get_or_create(name='Principal')
        self.accountant_group, _ = Group.objects.get_or_create(name='Accountant')
        self.teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        self.student_group, _ = Group.objects.get_or_create(name='Student')
        self.guardian_group, _ = Group.objects.get_or_create(name='Guardian')

        self.admin_user = User.objects.create_user(username='fee_admin', password='pw')
        self.admin_user.groups.add(self.admin_group)

        self.principal_user = User.objects.create_user(username='fee_principal', password='pw')
        self.principal_user.groups.add(self.principal_group)

        self.accountant_user = User.objects.create_user(username='fee_accountant', password='pw')
        self.accountant_user.groups.add(self.accountant_group)

        self.teacher_user = User.objects.create_user(username='fee_teacher', password='pw')
        self.teacher_user.groups.add(self.teacher_group)

        self.student_user = User.objects.create_user(username='fee_student', password='pw')
        self.student_user.groups.add(self.student_group)

        self.parent_user = User.objects.create_user(username='fee_parent', password='pw')
        self.parent_user.groups.add(self.guardian_group)

        self.other_parent_user = User.objects.create_user(username='fee_other_parent', password='pw')
        self.other_parent_user.groups.add(self.guardian_group)

        self.ay = AcademicYear.objects.create(
            name='2026-2027',
            start_date=datetime.date(2026, 4, 1),
            end_date=datetime.date(2027, 3, 31),
            is_active=True,
        )
        self.grade = ClassGrade.objects.create(name='Class 6', display_order=6)
        self.ac = AcademicClass.objects.create(academic_year=self.ay, class_grade=self.grade)
        self.sec = Section.objects.create(academic_class=self.ac, name='A')

        # Family 1
        self.family1 = Family.objects.create(family_label='Verma Family')
        self.guardian1 = Guardian.objects.create(
            family=self.family1, full_name='Anil Verma', mobile_number='9000000001', user=self.parent_user
        )
        self.family1.primary_guardian = self.guardian1
        self.family1.save()

        self.student1 = Student.objects.create(
            admission_number='FEE-001',
            first_name='Riya',
            last_name='Verma',
            date_of_birth=datetime.date(2015, 1, 1),
            gender='FEMALE',
            family=self.family1,
            user=self.student_user,
        )
        StudentEnrolment.objects.create(
            student=self.student1,
            academic_year=self.ay,
            academic_class=self.ac,
            section=self.sec,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        )

        # Family 2 (for ownership isolation)
        self.family2 = Family.objects.create(family_label='Gupta Family')
        self.guardian2 = Guardian.objects.create(
            family=self.family2, full_name='Sunil Gupta', mobile_number='9000000002', user=self.other_parent_user
        )
        self.family2.primary_guardian = self.guardian2
        self.family2.save()
        self.student2 = Student.objects.create(
            admission_number='FEE-002',
            first_name='Kabir',
            last_name='Gupta',
            date_of_birth=datetime.date(2015, 2, 2),
            gender='MALE',
            family=self.family2,
        )
        StudentEnrolment.objects.create(
            student=self.student2,
            academic_year=self.ay,
            academic_class=self.ac,
            section=self.sec,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        )

        for code, name in [
            ('tuition', 'Tuition'),
            ('admission', 'Admission'),
            ('transport', 'Transport'),
            ('examination', 'Examination'),
            ('library', 'Library'),
            ('lab', 'Lab'),
            ('sports', 'Sports'),
            ('development', 'Development'),
            ('annual-charges', 'Annual Charges'),
            ('miscellaneous', 'Miscellaneous'),
        ]:
            FeeHead.objects.get_or_create(code=code, defaults={'name': name, 'is_system': True, 'is_active': True})

        self.tuition = FeeHead.objects.get(code='tuition')
        self.transport = FeeHead.objects.get(code='transport')

    def _create_sample_structure(self):
        return create_fee_structure(
            academic_year=self.ay,
            class_obj=self.ac,
            notes='Standard 2026-27',
            items_data=[
                {
                    'fee_head': self.tuition,
                    'amount_paise': 240000,  # Rs. 2400.00
                    'instalments_count': 2,
                    'instalment_schedule': [
                        {'sequence': 1, 'due_date': '2026-05-10', 'amount_paise': 120000},
                        {'sequence': 2, 'due_date': '2026-10-10', 'amount_paise': 120000},
                    ],
                },
                {
                    'fee_head': self.transport,
                    'amount_paise': 60000,  # Rs. 600.00
                    'instalments_count': 2,
                    'instalment_schedule': [
                        {'sequence': 1, 'due_date': '2026-05-10', 'amount_paise': 30000},
                        {'sequence': 2, 'due_date': '2026-10-10', 'amount_paise': 30000},
                    ],
                },
            ],
            user=self.admin_user,
        )

    def test_seeded_heads_and_deactivation_when_referenced(self):
        self.assertEqual(FeeHead.objects.filter(is_system=True).count(), 10)
        with self.assertRaises(ValidationError):
            delete_or_deactivate_fee_head(fee_head=self.tuition, user=self.admin_user)

        custom = create_fee_head(name='Robotics Club', user=self.admin_user)
        self._create_sample_structure()

        # Referenced head cannot be deleted; unreferenced can be deleted
        res = delete_or_deactivate_fee_head(fee_head=custom, user=self.admin_user)
        self.assertEqual(res['action'], 'deleted')

    def test_structure_versioning_and_ledger_idempotency_and_overrides(self):
        fs_v1 = self._create_sample_structure()
        self.assertEqual(fs_v1.version, 1)

        # Exclude transport for student1
        upsert_student_fee_override(
            student=self.student1,
            academic_year=self.ay,
            fee_head=self.transport,
            excluded=True,
            amount_paise_override=None,
            reason='Does not use school bus',
            user=self.admin_user,
        )

        # Generate ledger
        res1 = generate_ledger_for_class(class_id=self.ac.id, academic_year_id=self.ay.id, user=self.admin_user)
        self.assertEqual(res1['created_invoices'], 4)  # 2 students x 2 instalments

        # Idempotent re-run creates 0 new invoices
        res2 = generate_ledger_for_class(class_id=self.ac.id, academic_year_id=self.ay.id, user=self.accountant_user)
        self.assertEqual(res2['created_invoices'], 0)
        self.assertEqual(res2['skipped_existing'], 4)

        inv_s1 = Invoice.objects.get(student=self.student1, instalment_sequence=1)
        inv_s2 = Invoice.objects.get(student=self.student2, instalment_sequence=1)
        self.assertEqual(inv_s1.total_paise, 120000)  # Transport excluded
        self.assertEqual(inv_s2.total_paise, 150000)  # Tuition + Transport

        # New structure version does not mutate old invoices
        fs_v2 = create_new_fee_structure_version(
            base_structure=fs_v1,
            items_data=[
                {
                    'fee_head': self.tuition,
                    'amount_paise': 300000,
                    'instalments_count': 1,
                    'instalment_schedule': [{'sequence': 1, 'due_date': '2026-05-10', 'amount_paise': 300000}],
                }
            ],
            user=self.admin_user,
        )
        self.assertEqual(fs_v2.version, 2)
        fs_v1.refresh_from_db()
        self.assertFalse(fs_v1.is_active)
        inv_s1.refresh_from_db()
        self.assertEqual(inv_s1.fee_structure_version_id, fs_v1.id)

    def test_concessions_waivers_late_fee_and_no_partial_or_reversal(self):
        self._create_sample_structure()
        generate_ledger_for_class(class_id=self.ac.id, academic_year_id=self.ay.id, user=self.admin_user)
        inv = Invoice.objects.get(student=self.student2, instalment_sequence=1)  # 150000 paise

        # 1. Apply 20% (2000 bps) concession on Tuition (120000 -> -24000 = 96000; total = 126000)
        apply_concession_to_invoice(
            invoice=inv,
            fee_head=self.tuition,
            concession_type=ConcessionType.PERCENTAGE,
            value=2000,
            reason='Merit scholarship',
            user=self.admin_user,
        )
        inv.refresh_from_db()
        self.assertEqual(inv.total_paise, 126000)

        # 2. Add late fee (4000 paise -> total = 130000)
        add_late_fee(invoice=inv, amount_paise=4000, note='Late payment', user=self.accountant_user)
        inv.refresh_from_db()
        self.assertEqual(inv.total_paise, 130000)

        # 3. Apply waiver (30000 paise -> outstanding = 100000)
        apply_waiver(invoice=inv, amount_paise=30000, reason='Hardship grant', user=self.admin_user)
        inv.refresh_from_db()
        self.assertEqual(inv.outstanding_paise, 100000)

        # Waiver exceeding outstanding fails
        with self.assertRaises(ValidationError):
            apply_waiver(invoice=inv, amount_paise=100001, reason='Too much', user=self.admin_user)

        # 4. Partial manual payment rejected
        with self.assertRaises(ValidationError):
            record_manual_payment(
                invoice=inv,
                method=PaymentMethod.CASH,
                user=self.accountant_user,
                supplied_amount_paise=50000,
            )

        # 5. Exact manual payment succeeds and generates Receipt + PDF
        payment, receipt = record_manual_payment(
            invoice=inv,
            method=PaymentMethod.CASH,
            reference='CASH-101',
            user=self.accountant_user,
        )
        self.assertEqual(payment.amount_paise, 100000)
        inv.refresh_from_db()
        self.assertEqual(inv.effective_status, InvoiceStatus.FULLY_PAID)
        self.assertEqual(inv.outstanding_paise, 0)
        self.assertTrue(receipt.receipt_number.startswith('REC-2026-'))

        # 6. Payment is immutable (no update, no delete/reversal)
        with self.assertRaises(PermissionDenied):
            payment.note = 'Tampered'
            payment.save()
        with self.assertRaises(PermissionDenied):
            payment.delete()

        # 7. Cannot add late fee, concession, waiver, or second payment to FULLY_PAID invoice
        with self.assertRaises(ValidationError):
            add_late_fee(invoice=inv, amount_paise=500, user=self.admin_user)
        with self.assertRaises(ValidationError):
            apply_concession_to_invoice(
                invoice=inv, fee_head=None, concession_type=ConcessionType.FIXED, value=100, reason='Late', user=self.admin_user
            )
        with self.assertRaises(ValidationError):
            apply_waiver(invoice=inv, amount_paise=100, reason='Late', user=self.admin_user)
        with self.assertRaises(ValidationError):
            record_manual_payment(invoice=inv, method=PaymentMethod.CASH, user=self.accountant_user)

        # 8. Receipt PDF download works
        self.client.force_authenticate(user=self.admin_user)
        pdf_res = self.client.get(f'/api/v1/receipts/{receipt.id}/pdf/')
        self.assertEqual(pdf_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_res['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_res.content.startswith(b'%PDF'))

    def test_online_payment_mock_provider_and_webhook_confirm_race_idempotency(self):
        self._create_sample_structure()
        generate_ledger_for_class(class_id=self.ac.id, academic_year_id=self.ay.id, user=self.admin_user)
        inv = Invoice.objects.get(student=self.student1, instalment_sequence=1)

        # Parent initiates online payment
        self.client.force_authenticate(user=self.parent_user)
        # Passing custom partial amount is rejected
        bad_res = self.client.post(f'/api/v1/portal/fees/{inv.id}/pay-online/', {'amount_paise': 100}, format='json')
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        init_res = self.client.post(f'/api/v1/portal/fees/{inv.id}/pay-online/', {}, format='json')
        self.assertEqual(init_res.status_code, status.HTTP_201_CREATED)
        order_id = init_res.data['provider_order_id']

        # Mock gateway HTML page renders
        gw_res = self.client.get(f'/mock-gateway/{order_id}')
        self.assertEqual(gw_res.status_code, status.HTTP_200_OK)
        self.assertIn(b'Simulated Payment Gateway', gw_res.content)

        # Simulate callback + confirm + duplicate webhook delivery
        provider = MockProvider()
        pay_id = 'mock_pay_race_test_001'
        sig = provider.compute_signature(order_id, pay_id)

        # 1. Confirm online
        conf_res = self.client.post(
            f'/api/v1/portal/fees/{inv.id}/confirm-online/',
            {'provider_order_id': order_id, 'provider_payment_id': pay_id, 'signature': sig},
            format='json',
        )
        self.assertEqual(conf_res.status_code, status.HTTP_200_OK)

        # 2. Webhook arrives with same provider_payment_id -> idempotent, still 1 Payment & 1 Receipt
        wh_body = json.dumps({
            'event': 'payment.captured',
            'payment': {'provider_order_id': order_id, 'provider_payment_id': pay_id, 'amount_paise': inv.total_paise},
        }).encode('utf-8')
        wh_sig = provider.compute_webhook_signature(wh_body)
        wh_res = self.client.post(
            '/api/v1/webhooks/payments/',
            data=wh_body,
            content_type='application/json',
            HTTP_X_MOCK_SIGNATURE=wh_sig,
        )
        self.assertEqual(wh_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Payment.objects.filter(invoice=inv).count(), 1)
        self.assertEqual(Receipt.objects.filter(payment__invoice=inv).count(), 1)

        # RazorpayProvider raises NotImplementedError stub
        with self.assertRaises(NotImplementedError):
            RazorpayProvider().create_order(invoice=inv, amount_paise=100, student=self.student1)

    def test_student_portal_403_and_parent_ownership_and_rbac(self):
        self._create_sample_structure()
        generate_ledger_for_class(class_id=self.ac.id, academic_year_id=self.ay.id, user=self.admin_user)
        inv1 = Invoice.objects.get(student=self.student1, instalment_sequence=1)
        inv2 = Invoice.objects.get(student=self.student2, instalment_sequence=1)

        # 1. Student receives 403 on EVERY fee URL
        self.client.force_authenticate(user=self.student_user)
        for url in [
            '/api/v1/fee-heads/',
            '/api/v1/fee-structures/',
            '/api/v1/invoices/',
            '/api/v1/payments/',
            '/api/v1/receipts/',
            '/api/v1/reports/collection/',
            '/api/v1/portal/fees/',
            f'/api/v1/portal/fees/{inv1.id}/',
        ]:
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, f"Expected 403 on {url} for student")

        # 2. Parent sees only own child (student1), not student2
        self.client.force_authenticate(user=self.parent_user)
        portal_list = self.client.get('/api/v1/portal/fees/')
        self.assertEqual(portal_list.status_code, status.HTTP_200_OK)
        ids = [i['id'] for i in portal_list.data['results']]
        self.assertIn(str(inv1.id), ids)
        self.assertNotIn(str(inv2.id), ids)
        self.assertEqual(self.client.get(f'/api/v1/portal/fees/{inv2.id}/').status_code, status.HTTP_404_NOT_FOUND)

        # 3. Principal is read-only (can view reports/invoices, cannot mutate structures or apply waivers)
        self.client.force_authenticate(user=self.principal_user)
        self.assertEqual(self.client.get('/api/v1/invoices/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api/v1/reports/collection/?export=csv').status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(f'/api/v1/invoices/{inv1.id}/waivers/', {'amount_paise': 100, 'reason': 'No'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # 4. Accountant can record manual payment and add late fee, CANNOT edit structures or apply waivers
        self.client.force_authenticate(user=self.accountant_user)
        self.assertEqual(
            self.client.post('/api/v1/fee-heads/', {'name': 'Forbidden'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(f'/api/v1/invoices/{inv1.id}/waivers/', {'amount_paise': 100, 'reason': 'No'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(f'/api/v1/invoices/{inv1.id}/payments/manual/', {'method': 'CASH'}, format='json').status_code,
            status.HTTP_201_CREATED,
        )

        # 5. Teacher has zero access
        self.client.force_authenticate(user=self.teacher_user)
        self.assertEqual(self.client.get('/api/v1/invoices/').status_code, status.HTTP_403_FORBIDDEN)

        # 6. Activity logs recorded
        fee_logs = ActivityLog.objects.filter(module=ModuleChoices.FEES)
        self.assertEqual(fee_logs.count(), 4)
        self.assertTrue(fee_logs.filter(action='payment.manual_recorded').exists())
        self.assertTrue(fee_logs.filter(action='receipt.issued').exists())

    def test_invoice_level_concession_school_ledger_and_structure_delete(self):
        # Add second class without a fee structure to verify whole-school skip
        grade7 = ClassGrade.objects.create(name='Class 7', display_order=7)
        ac7 = AcademicClass.objects.create(academic_year=self.ay, class_grade=grade7)

        self._create_sample_structure()
        self.client.force_authenticate(user=self.admin_user)

        # 1. Whole-school ledger generation skips Class 7 (no structure)
        school_res = self.client.post(
            '/api/v1/ledger/generate-school/',
            {'academic_year_id': str(self.ay.id)},
            format='json',
        )
        self.assertEqual(school_res.status_code, status.HTTP_200_OK)
        self.assertEqual(school_res.data['classes_processed'], 1)
        self.assertEqual(school_res.data['classes_skipped'], 1)
        self.assertEqual(school_res.data['created_invoices'], 4)

        # 2. Class summary endpoint returns both classes
        summary_res = self.client.get(f'/api/v1/ledger/class-summary/?academic_year_id={self.ay.id}')
        self.assertEqual(summary_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(summary_res.data['classes']), 2)

        # 3. Invoice-level concession (fee_head=None) deducts from complete total
        inv = Invoice.objects.get(student=self.student1, instalment_sequence=1)  # 150000 paise
        apply_concession_to_invoice(
            invoice=inv,
            fee_head=None,
            concession_type=ConcessionType.PERCENTAGE,
            value=1000,  # 10%
            reason='Sibling total discount',
            user=self.admin_user,
        )
        inv.refresh_from_db()
        self.assertEqual(inv.concession_paise, 15000)
        self.assertEqual(inv.total_paise, 135000)

        # 4. Deleting a referenced fee structure deactivates instead of crashing
        fs = FeeStructure.objects.get(academic_year=self.ay, class_obj=self.ac, is_active=True)
        del_res = self.client.delete(f'/api/v1/fee-structures/{fs.id}/')
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        fs.refresh_from_db()
        self.assertFalse(fs.is_active)
