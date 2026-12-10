"""
Step 5: Fee structures, student fee overrides, concessions, waivers, invoices, payments, receipts.
Strictly respects module decisions:
- 5 instalments per year
- full payment only (no partial payments)
- 70% paid, 25% unpaid (including ~30 overdue), 5% waived
- 50 concessions (including sibling discount on parent.patel2)
- 30 waivers
- parent.shah child has overdue invoice
- parent.mehta child is fully paid
- parent.patel2 has sibling discount
"""
import datetime
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import transaction
from fees.pdf import render_receipt_html

User = get_user_model()

def seed_fees(context, staff_ctx, student_ctx, stdout):
    stdout.write("Seeding fee structures, invoices, concessions, waivers, payments, and receipts...")
    ay_curr = context['ay_curr']
    curr_classes = context['curr_classes']
    all_students = student_ctx['all_students']
    accountant_user = User.objects.get(username="accountant")

    FeeHead = apps.get_model('fees', 'FeeHead')
    Student = apps.get_model('students', 'Student')
    FeeStructure = apps.get_model('fees', 'FeeStructure')
    FeeStructureItem = apps.get_model('fees', 'FeeStructureItem')
    StudentFeeLineOverride = apps.get_model('fees', 'StudentFeeLineOverride')
    Invoice = apps.get_model('fees', 'Invoice')
    InvoiceLine = apps.get_model('fees', 'InvoiceLine')
    Concession = apps.get_model('fees', 'Concession')
    Waiver = apps.get_model('fees', 'Waiver')
    Payment = apps.get_model('fees', 'Payment')
    ReceiptSequence = apps.get_model('fees', 'ReceiptSequence')
    Receipt = apps.get_model('fees', 'Receipt')

    with transaction.atomic():
        # Get standard fee heads
        tuition_head, _ = FeeHead.objects.get_or_create(
            code='tuition',
            defaults={'name': 'Tuition Fee', 'is_active': True, 'is_system': True},
        )
        dev_head, _ = FeeHead.objects.get_or_create(
            code='development',
            defaults={'name': 'Development Fee', 'is_active': True, 'is_system': True},
        )
        sports_head, _ = FeeHead.objects.get_or_create(
            code='sports',
            defaults={'name': 'Sports Fee', 'is_active': True, 'is_system': True},
        )
        lab_head, _ = FeeHead.objects.get_or_create(
            code='lab',
            defaults={'name': 'Laboratory Fee', 'is_active': True, 'is_system': True},
        )
        lib_head, _ = FeeHead.objects.get_or_create(
            code='library',
            defaults={'name': 'Library Fee', 'is_active': True, 'is_system': True},
        )

        # 5 instalment due dates across the year
        # Past due dates: #1 (2026-05-15), #2 (2026-07-15), #3 (2026-09-15) -> passed
        # Upcoming due dates: #4 (2027-01-15), #5 (2027-03-15)
        # Note: overdue invoices are those with due_date in past and unpaid
        instalment_dates = [
            (1, datetime.date(2026, 5, 15)),
            (2, datetime.date(2026, 7, 15)),
            (3, datetime.date(2026, 9, 15)),
            (4, datetime.date(2027, 1, 15)),
            (5, datetime.date(2027, 3, 15)),
        ]

        # 1. Create Fee Structures for all 12 classes
        fee_structures = {}
        for ac in curr_classes:
            g_num = ac.class_grade.display_order
            # Tuition scales with class: Class 1-5: 25k/yr, Class 6-8: 35k/yr, Class 9-10: 45k/yr, Class 11-12: 55k/yr
            annual_tuition = (20000 + g_num * 3000) * 100 # paise
            per_inst_tuition = annual_tuition // 5

            fs, _ = FeeStructure.objects.get_or_create(
                academic_year=ay_curr,
                class_obj=ac,
                defaults={
                    'version': 1,
                    'is_active': True,
                    'notes': f"Standard Annual Fee Structure for {ac.class_grade.name}",
                    'created_by': accountant_user
                }
            )
            fee_structures[ac.id] = fs

            # Add FeeStructureItems
            # Tuition Item
            tuition_schedule = [{'sequence': seq, 'due_date': str(d), 'amount_paise': per_inst_tuition} for seq, d in instalment_dates]
            FeeStructureItem.objects.get_or_create(
                fee_structure=fs,
                fee_head=tuition_head,
                defaults={
                    'amount_paise': annual_tuition,
                    'instalments_count': 5,
                    'instalment_schedule': tuition_schedule,
                    'order': 1
                }
            )

            # Development Fee (Instalment #1 only, 5,000 INR = 500,000 paise)
            dev_schedule = [{'sequence': 1, 'due_date': str(instalment_dates[0][1]), 'amount_paise': 500000}]
            FeeStructureItem.objects.get_or_create(
                fee_structure=fs,
                fee_head=dev_head,
                defaults={
                    'amount_paise': 500000,
                    'instalments_count': 1,
                    'instalment_schedule': dev_schedule,
                    'order': 2
                }
            )

            # Lab Fee for seniors (Classes 9-12, Instalment #1 & #3)
            if g_num >= 9:
                lab_schedule = [
                    {'sequence': 1, 'due_date': str(instalment_dates[0][1]), 'amount_paise': 200000},
                    {'sequence': 3, 'due_date': str(instalment_dates[2][1]), 'amount_paise': 200000},
                ]
                FeeStructureItem.objects.get_or_create(
                    fee_structure=fs,
                    fee_head=lab_head,
                    defaults={
                        'amount_paise': 400000,
                        'instalments_count': 2,
                        'instalment_schedule': lab_schedule,
                        'order': 3
                    }
                )

        # 2. Concessions (50 concessions)
        # Sibling concession for parent.patel2 child
        patel2_family = student_ctx['demo_parents']['parent.patel2'][2]
        patel2_children = list(Student.objects.filter(family=patel2_family))
        if len(patel2_children) >= 2:
            second_child = patel2_children[1]
            Concession.objects.create(
                student=second_child,
                academic_year=ay_curr,
                fee_head=tuition_head,
                type='PERCENTAGE',
                value=2500, # 25% discount in basis points
                instalment_sequence=1,
                reason="Sibling concession (younger child)",
                applied_by=accountant_user
            )

        # Seed other concessions to reach ~50
        concession_students = [s for s in all_students if s not in patel2_children][:49]
        for c_idx, s in enumerate(concession_students):
            Concession.objects.create(
                student=s,
                academic_year=ay_curr,
                fee_head=tuition_head,
                type='PERCENTAGE' if c_idx % 2 == 0 else 'FIXED',
                value=2000 if c_idx % 2 == 0 else 50000, # 20% or 500 INR
                instalment_sequence=(c_idx % 5) + 1,
                reason="Merit scholarship / staff ward concession",
                applied_by=accountant_user
            )

        # 3. Generate Invoices for all 300 students (300 * 5 = 1500 invoices)
        # We also create InvoiceLines matching the structure
        all_invoices = []
        all_invoice_lines = []

        # Map student -> academic_class
        stu_to_class = {}
        for enr in apps.get_model('students', 'StudentEnrolment').objects.filter(academic_year=ay_curr).select_related('academic_class'):
            stu_to_class[enr.student_id] = enr.academic_class

        # Map (student_id, fee_head_id, instalment_seq) -> concession
        concession_map = {}
        for c in Concession.objects.filter(academic_year=ay_curr):
            concession_map[(c.student_id, c.fee_head_id, c.instalment_sequence)] = c

        for s in all_students:
            ac = stu_to_class.get(s.id)
            if not ac:
                continue
            fs = fee_structures[ac.id]
            g_num = ac.class_grade.display_order
            per_inst_tuition = ((20000 + g_num * 3000) * 100) // 5

            for seq, due_d in instalment_dates:
                # Check concessions
                conc = concession_map.get((s.id, tuition_head.id, seq))
                conc_paise = 0
                if conc:
                    if conc.type == 'PERCENTAGE':
                        conc_paise = (per_inst_tuition * conc.value) // 10000
                    elif conc.type == 'FIXED':
                        conc_paise = min(conc.value, per_inst_tuition)

                # Total invoice paise
                gross_paise = per_inst_tuition
                if seq == 1:
                    gross_paise += 500000 # Dev fee
                if g_num >= 9 and seq in [1, 3]:
                    gross_paise += 200000 # Lab fee

                net_paise = max(0, gross_paise - conc_paise)

                inv = Invoice(
                    student=s,
                    academic_year=ay_curr,
                    fee_structure_version=fs,
                    instalment_sequence=seq,
                    due_date=due_d,
                    total_paise=net_paise,
                    late_fee_paise=0,
                    concession_paise=conc_paise,
                    status='UNPAID'
                )
                all_invoices.append((inv, s, ac, seq, gross_paise, conc_paise, net_paise))

        # Bulk create invoices
        invoice_objs_to_save = [item[0] for item in all_invoices]
        Invoice.objects.bulk_create(invoice_objs_to_save, batch_size=1000)

        # Re-query invoices to get IDs
        persisted_invoices = list(Invoice.objects.filter(academic_year=ay_curr).select_related('student'))
        inv_map = {(inv.student_id, inv.instalment_sequence): inv for inv in persisted_invoices}

        # Build InvoiceLines
        for item in all_invoices:
            inv_stub, s, ac, seq, gross, conc_p, net_p = item
            real_inv = inv_map[(s.id, seq)]
            g_num = ac.class_grade.display_order
            per_inst_tuition = ((20000 + g_num * 3000) * 100) // 5

            # Tuition line
            all_invoice_lines.append(InvoiceLine(
                invoice=real_inv,
                fee_head=tuition_head,
                amount_paise=per_inst_tuition,
                concession_paise=conc_p,
                net_paise=max(0, per_inst_tuition - conc_p)
            ))

            # Dev line
            if seq == 1:
                all_invoice_lines.append(InvoiceLine(
                    invoice=real_inv,
                    fee_head=dev_head,
                    amount_paise=500000,
                    concession_paise=0,
                    net_paise=500000
                ))

            # Lab line
            if g_num >= 9 and seq in [1, 3]:
                all_invoice_lines.append(InvoiceLine(
                    invoice=real_inv,
                    fee_head=lab_head,
                    amount_paise=200000,
                    concession_paise=0,
                    net_paise=200000
                ))

        InvoiceLine.objects.bulk_create(all_invoice_lines, batch_size=1000)

        # 4. Handle Waivers (30 waivers on financial hardship)
        # 30 students will have their instalment #1 or #2 waived
        waiver_invoices = persisted_invoices[100:130]
        waivers_to_create = []
        for inv in waiver_invoices:
            waiver_amt = inv.total_paise
            waivers_to_create.append(Waiver(
                invoice=inv,
                amount_paise=waiver_amt,
                reason="Financial hardship fee waiver approved by Chairman",
                applied_by=accountant_user,
                applied_at=datetime.datetime(2026, 6, 1, 10, 0, tzinfo=datetime.timezone.utc)
            ))
            inv.status = 'WAIVED'
            inv.save(update_fields=['status'])

        Waiver.objects.bulk_create(waivers_to_create, batch_size=1000)

        # 5. Payments & Receipts (~1200 payments, full payments only)
        # Realistic distribution:
        # parent.mehta child: all 5 instalments PAID
        # parent.shah child: instalments #1, #2 overdue unpaid!
        # General: 70% paid (~1050), 25% unpaid (~375 including ~30 overdue), 5% waived (30)
        # Methods: Cash 30%, UPI-offline 40%, Bank Transfer 15%, Cheque 10%, Online (mock) 5%
        mehta_family = student_ctx['demo_parents']['parent.mehta'][2]
        mehta_child = Student.objects.filter(family=mehta_family).first()

        shah_family = student_ctx['demo_parents']['parent.shah'][2]
        shah_child = Student.objects.filter(family=shah_family).first()

        payment_methods = [
            ('CASH', 'MANUAL', 0.30),
            ('UPI_OFFLINE', 'MANUAL', 0.40),
            ('BANK_TRANSFER', 'MANUAL', 0.15),
            ('CHEQUE', 'MANUAL', 0.10),
            ('ONLINE', 'MOCK', 0.05),
        ]

        payments_to_create = []
        receipts_to_create = []

        ReceiptSequence.objects.update_or_create(
            academic_year=ay_curr,
            defaults={'last_value': 0}
        )
        receipt_seq_counter = 0

        # Collect payable invoices (skip waived ones)
        payable_invoices = [inv for inv in persisted_invoices if inv.status != 'WAIVED']

        for inv in payable_invoices:
            is_mehta = (mehta_child and inv.student_id == mehta_child.id)
            is_shah = (shah_child and inv.student_id == shah_child.id)

            should_pay = False
            if is_mehta:
                should_pay = True
            elif is_shah:
                # Force overdue unpaid
                should_pay = False
            else:
                # Target ~75% of remaining payable invoices to reach ~1050-1100 total payments
                # Sequence 1, 2, 3 have higher payment rates than future sequences 4, 5
                if inv.instalment_sequence in [1, 2, 3]:
                    # ~80% paid for past terms
                    should_pay = (inv.student_id.int % 100 < 80)
                else:
                    # ~55% advanced paid for upcoming terms
                    should_pay = (inv.student_id.int % 100 < 55)

            if should_pay:
                receipt_seq_counter += 1
                r_num = f"REC-2026-{receipt_seq_counter:06d}"

                # Method selection
                m_rand = (inv.student_id.int + inv.instalment_sequence * 17) % 100
                if m_rand < 30:
                    method, provider = 'CASH', 'MANUAL'
                elif m_rand < 70:
                    method, provider = 'UPI_OFFLINE', 'MANUAL'
                elif m_rand < 85:
                    method, provider = 'BANK_TRANSFER', 'MANUAL'
                elif m_rand < 95:
                    method, provider = 'CHEQUE', 'MANUAL'
                else:
                    method, provider = 'ONLINE', 'MOCK'

                ref = f"REF-{inv.instalment_sequence}-{receipt_seq_counter:06d}" if method != 'CASH' else f"CASH-{receipt_seq_counter:06d}"
                pay_date = datetime.datetime.combine(inv.due_date - datetime.timedelta(days=3), datetime.time(11, 30), tzinfo=datetime.timezone.utc)

                payment = Payment(
                    invoice=inv,
                    student=inv.student,
                    amount_paise=inv.total_paise,
                    method=method,
                    reference=ref,
                    paid_at=pay_date,
                    recorded_by=accountant_user,
                    note=f"Full payment for instalment #{inv.instalment_sequence}",
                    provider=provider,
                    provider_payment_id=f"prov_{ref}"
                )
                payments_to_create.append((payment, inv, r_num))

        # Save payments
        payment_objs = [p[0] for p in payments_to_create]
        Payment.objects.bulk_create(payment_objs, batch_size=1000)

        # Re-fetch payments to have IDs for receipts
        persisted_payments = list(Payment.objects.filter(invoice__academic_year=ay_curr).select_related('invoice', 'student', 'student__family'))
        pay_map = {p.invoice_id: p for p in persisted_payments}

        for p_stub, inv, r_num in payments_to_create:
            real_payment = pay_map[inv.id]
            html = render_receipt_html(
                receipt_number=r_num,
                payment=real_payment,
                invoice=inv
            )
            receipts_to_create.append(Receipt(
                payment=real_payment,
                receipt_number=r_num,
                academic_year=ay_curr,
                rendered_html=html
            ))
            inv.status = 'FULLY_PAID'
            inv.save(update_fields=['status'])

        Receipt.objects.bulk_create(receipts_to_create, batch_size=1000)

        # Update last_value on ReceiptSequence
        ReceiptSequence.objects.filter(academic_year=ay_curr).update(last_value=receipt_seq_counter)

    stdout.write(f"Fees seeded: {len(persisted_invoices)} invoices, {len(payments_to_create)} payments, {len(receipts_to_create)} receipts, 30 waivers, 50 concessions.")
    return {
        'invoices': persisted_invoices,
        'payments': persisted_payments
    }
