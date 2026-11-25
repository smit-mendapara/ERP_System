import datetime
from typing import List, Optional
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify

from academics.models import AcademicYear, AcademicClass
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from students.models import Student, StudentEnrolment

from .models import (
    FeeHead,
    FeeStructure,
    FeeStructureItem,
    StudentFeeLineOverride,
    Invoice,
    InvoiceLine,
    InvoiceStatus,
    Concession,
    ConcessionType,
    Waiver,
    Payment,
    PaymentMethod,
    PaymentProviderType,
    PaymentAttempt,
    PaymentAttemptStatus,
    Receipt,
    ReceiptSequence,
)
from .pdf import render_receipt_html
from .providers import get_payment_provider


# ==============================================================================
# 1. Fee Head Services
# ==============================================================================

@transaction.atomic
def create_fee_head(*, name: str, code: str = "", description: str = "", user) -> FeeHead:
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValidationError({"name": "Fee head name is required."})
    clean_code = slugify(code or clean_name)
    if not clean_code:
        raise ValidationError({"code": "Valid slug code is required."})
    if FeeHead.objects.filter(code=clean_code).exists():
        raise ValidationError({"code": f"Fee head with code '{clean_code}' already exists."})

    fh = FeeHead.objects.create(
        code=clean_code,
        name=clean_name,
        description=(description or "").strip(),
        is_active=True,
        is_system=False,
    )
    log_activity(
        actor=user,
        action=ActionChoices.FEE_HEAD_CREATED,
        module=ModuleChoices.FEES,
        entity_type='FeeHead',
        entity_id=str(fh.id),
        entity_display=fh.name,
        description=f"Created fee head '{fh.name}' ({fh.code}).",
    )
    return fh


@transaction.atomic
def update_fee_head(*, fee_head: FeeHead, data: dict, user) -> FeeHead:
    if 'name' in data and data['name'] is not None:
        fee_head.name = data['name'].strip()
    if 'description' in data and data['description'] is not None:
        fee_head.description = data['description'].strip()
    if 'is_active' in data and data['is_active'] is not None:
        fee_head.is_active = bool(data['is_active'])
    fee_head.save()

    action = ActionChoices.FEE_HEAD_DEACTIVATED if not fee_head.is_active else ActionChoices.FEE_HEAD_EDITED
    log_activity(
        actor=user,
        action=action,
        module=ModuleChoices.FEES,
        entity_type='FeeHead',
        entity_id=str(fee_head.id),
        entity_display=fee_head.name,
        description=f"Updated fee head '{fee_head.name}' (active={fee_head.is_active}).",
    )
    return fee_head


@transaction.atomic
def delete_or_deactivate_fee_head(*, fee_head: FeeHead, user) -> dict:
    if fee_head.is_system:
        raise ValidationError("System-seeded fee heads cannot be deleted. Deactivate instead.")
    is_referenced = fee_head.structure_items.exists() or fee_head.invoice_lines.exists()
    if is_referenced:
        fee_head.is_active = False
        fee_head.save(update_fields=['is_active', 'updated_at'])
        log_activity(
            actor=user,
            action=ActionChoices.FEE_HEAD_DEACTIVATED,
            module=ModuleChoices.FEES,
            entity_type='FeeHead',
            entity_id=str(fee_head.id),
            entity_display=fee_head.name,
            description=f"Deactivated referenced fee head '{fee_head.name}'.",
        )
        return {'action': 'deactivated', 'fee_head': fee_head}

    fh_id = str(fee_head.id)
    fh_name = fee_head.name
    fee_head.delete()
    log_activity(
        actor=user,
        action=ActionChoices.FEE_HEAD_DEACTIVATED,
        module=ModuleChoices.FEES,
        entity_type='FeeHead',
        entity_id=fh_id,
        entity_display=fh_name,
        description=f"Deleted unreferenced fee head '{fh_name}'.",
    )
    return {'action': 'deleted'}


# ==============================================================================
# 2. Fee Structure Services (Versioned)
# ==============================================================================

def _create_structure_items(fee_structure: FeeStructure, items_data: List[dict]):
    if not items_data:
        raise ValidationError({"items": "At least one fee head item is required."})
    seen_heads = set()
    for idx, item in enumerate(items_data):
        fee_head = item['fee_head']
        fh_id = str(fee_head.id if hasattr(fee_head, 'id') else fee_head)
        if fh_id in seen_heads:
            raise ValidationError({"items": "Duplicate fee head in fee structure."})
        seen_heads.add(fh_id)

        fs_item = FeeStructureItem(
            fee_structure=fee_structure,
            fee_head_id=fh_id,
            amount_paise=int(item['amount_paise']),
            instalments_count=int(item['instalments_count']),
            instalment_schedule=item['instalment_schedule'],
            order=int(item.get('order', idx)),
        )
        fs_item.full_clean()
        fs_item.save()


@transaction.atomic
def create_fee_structure(*, academic_year, class_obj, notes: str = "", items_data: List[dict], user) -> FeeStructure:
    if class_obj.academic_year_id != academic_year.id:
        raise ValidationError({"class_obj": "Selected class does not belong to the selected academic year."})

    # Deactivate any existing active version for (academic_year, class_obj)
    latest = (
        FeeStructure.objects.select_for_update()
        .filter(academic_year=academic_year, class_obj=class_obj)
        .order_by('-version')
        .first()
    )
    next_version = (latest.version + 1) if latest else 1
    FeeStructure.objects.filter(
        academic_year=academic_year, class_obj=class_obj, is_active=True
    ).update(is_active=False)

    fs = FeeStructure.objects.create(
        academic_year=academic_year,
        class_obj=class_obj,
        version=next_version,
        is_active=True,
        notes=(notes or "").strip(),
        created_by=user,
    )
    _create_structure_items(fs, items_data)

    log_activity(
        actor=user,
        action=ActionChoices.FEE_STRUCTURE_CREATED if next_version == 1 else ActionChoices.FEE_STRUCTURE_NEW_VERSION,
        module=ModuleChoices.FEES,
        entity_type='FeeStructure',
        entity_id=str(fs.id),
        entity_display=str(fs),
        description=f"Created fee structure v{next_version} for {class_obj} ({academic_year.name}).",
    )
    return fs


@transaction.atomic
def create_new_fee_structure_version(*, base_structure: FeeStructure, notes: str = None, items_data: List[dict], user) -> FeeStructure:
    """
    Editing a FeeStructure never mutates historical versions; it creates a new active version.
    """
    latest = (
        FeeStructure.objects.select_for_update()
        .filter(academic_year=base_structure.academic_year, class_obj=base_structure.class_obj)
        .order_by('-version')
        .first()
    )
    next_version = (latest.version + 1) if latest else base_structure.version + 1

    FeeStructure.objects.filter(
        academic_year=base_structure.academic_year,
        class_obj=base_structure.class_obj,
        is_active=True,
    ).update(is_active=False)

    new_fs = FeeStructure.objects.create(
        academic_year=base_structure.academic_year,
        class_obj=base_structure.class_obj,
        version=next_version,
        is_active=True,
        notes=(notes if notes is not None else base_structure.notes).strip(),
        created_by=user,
    )
    _create_structure_items(new_fs, items_data)

    log_activity(
        actor=user,
        action=ActionChoices.FEE_STRUCTURE_NEW_VERSION,
        module=ModuleChoices.FEES,
        entity_type='FeeStructure',
        entity_id=str(new_fs.id),
        entity_display=str(new_fs),
        description=f"Created fee structure v{next_version} for {base_structure.class_obj}.",
    )
    return new_fs


@transaction.atomic
def activate_fee_structure(*, fee_structure: FeeStructure, user) -> FeeStructure:
    FeeStructure.objects.filter(
        academic_year=fee_structure.academic_year,
        class_obj=fee_structure.class_obj,
        is_active=True,
    ).update(is_active=False)
    fee_structure.is_active = True
    fee_structure.save(update_fields=['is_active'])

    log_activity(
        actor=user,
        action=ActionChoices.FEE_STRUCTURE_ACTIVATED,
        module=ModuleChoices.FEES,
        entity_type='FeeStructure',
        entity_id=str(fee_structure.id),
        entity_display=str(fee_structure),
        description=f"Activated fee structure v{fee_structure.version} for {fee_structure.class_obj}.",
    )
    return fee_structure


@transaction.atomic
def delete_or_deactivate_fee_structure(*, fee_structure: FeeStructure, user) -> dict:
    """
    Deletes a FeeStructure if no invoices reference it; otherwise deactivates it to preserve invoice history.
    """
    if fee_structure.invoices.exists():
        fee_structure.is_active = False
        fee_structure.save(update_fields=['is_active'])
        log_activity(
            actor=user,
            action=ActionChoices.FEE_STRUCTURE_ACTIVATED,
            module=ModuleChoices.FEES,
            entity_type='FeeStructure',
            entity_id=str(fee_structure.id),
            entity_display=str(fee_structure),
            description=f"Deactivated referenced fee structure v{fee_structure.version} for {fee_structure.class_obj}.",
        )
        return {'action': 'deactivated'}

    fs_id = str(fee_structure.id)
    fs_display = str(fee_structure)
    fee_structure.delete()
    log_activity(
        actor=user,
        action=ActionChoices.FEE_HEAD_DEACTIVATED,
        module=ModuleChoices.FEES,
        entity_type='FeeStructure',
        entity_id=fs_id,
        entity_display=fs_display,
        description=f"Deleted unreferenced fee structure {fs_display}.",
    )
    return {'action': 'deleted'}


# ==============================================================================
# 3. Student Fee Line Override Services
# ==============================================================================

@transaction.atomic
def upsert_student_fee_override(*, student, academic_year, fee_head, excluded: bool, amount_paise_override: Optional[int], reason: str, user) -> StudentFeeLineOverride:
    if not (reason or "").strip():
        raise ValidationError({"reason": "Override reason is required."})
    if not excluded and amount_paise_override is None:
        raise ValidationError({"amount_paise_override": "Provide an override amount or mark excluded."})
    if amount_paise_override is not None and int(amount_paise_override) < 0:
        raise ValidationError({"amount_paise_override": "Override amount cannot be negative."})

    existing = StudentFeeLineOverride.objects.filter(
        student=student, academic_year=academic_year, fee_head=fee_head
    ).first()
    if existing:
        existing.excluded = bool(excluded)
        existing.amount_paise_override = None if excluded else int(amount_paise_override)
        existing.reason = reason.strip()
        existing.save()
        log_activity(
            actor=user,
            action=ActionChoices.STUDENT_OVERRIDE_EDITED,
            module=ModuleChoices.FEES,
            entity_type='StudentFeeLineOverride',
            entity_id=str(existing.id),
            entity_display=f"{student.admission_number} - {fee_head.name}",
            description=f"Updated fee override for {student.full_name} ({fee_head.name}).",
        )
        return existing

    override = StudentFeeLineOverride.objects.create(
        student=student,
        academic_year=academic_year,
        fee_head=fee_head,
        excluded=bool(excluded),
        amount_paise_override=None if excluded else int(amount_paise_override),
        reason=reason.strip(),
        created_by=user,
    )
    log_activity(
        actor=user,
        action=ActionChoices.STUDENT_OVERRIDE_CREATED,
        module=ModuleChoices.FEES,
        entity_type='StudentFeeLineOverride',
        entity_id=str(override.id),
        entity_display=f"{student.admission_number} - {fee_head.name}",
        description=f"Created fee override for {student.full_name} ({fee_head.name}).",
    )
    return override


# ==============================================================================
# 4. Concession & Ledger Generation Services
# ==============================================================================

def _compute_concession_paise(*, gross_paise: int, concession: Concession) -> int:
    if gross_paise <= 0:
        return 0
    if concession.type == ConcessionType.FULL_EXEMPTION:
        return gross_paise
    if concession.type == ConcessionType.PERCENTAGE:
        # Basis points (e.g. 2500 = 25.00%): integer floor division
        amt = (gross_paise * int(concession.value)) // 10000
        return min(gross_paise, max(0, amt))
    if concession.type == ConcessionType.FIXED:
        return min(gross_paise, max(0, int(concession.value)))
    return 0


def _resolve_item_instalment_amount(item: FeeStructureItem, seq: int, override: Optional[StudentFeeLineOverride]) -> int:
    if override:
        if override.excluded:
            return 0
        if override.amount_paise_override is not None:
            total_override = int(override.amount_paise_override)
            count = item.instalments_count
            base = total_override // count
            rem = total_override % count
            return base + (rem if seq == 1 else 0)
    for entry in item.instalment_schedule:
        if entry.get('sequence') == seq:
            return int(entry.get('amount_paise', 0))
    return 0


@transaction.atomic
def generate_ledger_for_class(*, class_id, academic_year_id, user) -> dict:
    """
    Idempotent ledger generation for all active enrolments in (class, academic_year).
    Creates one Invoice per (student, instalment_sequence) where no non-cancelled invoice exists.
    Applies StudentFeeLineOverrides and active Concessions.
    """
    academic_year = get_object_or_404(AcademicYear, id=academic_year_id)
    academic_class = get_object_or_404(AcademicClass, id=class_id, academic_year=academic_year)

    fee_structure = (
        FeeStructure.objects.filter(
            academic_year=academic_year,
            class_obj=academic_class,
            is_active=True,
        )
        .prefetch_related('items__fee_head')
        .first()
    )
    if not fee_structure:
        raise ValidationError("No active fee structure found for the selected class and academic year.")

    items = list(fee_structure.items.all())
    # Collect all sequences -> earliest due_date for that sequence
    seq_due_dates = {}
    for item in items:
        for entry in item.instalment_schedule:
            seq = entry['sequence']
            d_str = entry['due_date']
            d_obj = datetime.date.fromisoformat(d_str) if isinstance(d_str, str) else d_str
            if seq not in seq_due_dates or d_obj < seq_due_dates[seq]:
                seq_due_dates[seq] = d_obj

    enrolments = list(
        StudentEnrolment.objects.filter(
            academic_year=academic_year,
            academic_class=academic_class,
            status=StudentEnrolment.EnrolmentStatus.ACTIVE,
        ).select_related('student')
    )

    created_count = 0
    skipped_count = 0
    today = timezone.localdate()

    for enr in enrolments:
        student = enr.student
        overrides_by_head = {
            ov.fee_head_id: ov
            for ov in StudentFeeLineOverride.objects.filter(student=student, academic_year=academic_year)
        }
        active_concessions = list(
            Concession.objects.filter(
                student=student,
                academic_year=academic_year,
                revoked_at__isnull=True,
            )
        )

        for seq in sorted(seq_due_dates.keys()):
            exists = Invoice.objects.filter(
                student=student,
                academic_year=academic_year,
                instalment_sequence=seq,
            ).exclude(status=InvoiceStatus.CANCELLED).exists()
            if exists:
                skipped_count += 1
                continue

            due_date = seq_due_dates[seq]
            lines_to_create = []
            invoice_total = 0

            for item in items:
                has_seq = any(e.get('sequence') == seq for e in item.instalment_schedule)
                if not has_seq:
                    continue
                override = overrides_by_head.get(item.fee_head_id)
                if override and override.excluded:
                    continue

                gross = _resolve_item_instalment_amount(item, seq, override)
                if gross < 0:
                    gross = 0

                total_conc = 0
                for conc in active_concessions:
                    if conc.fee_head_id is not None and conc.fee_head_id != item.fee_head_id:
                        continue
                    if conc.instalment_sequence is not None and conc.instalment_sequence != seq:
                        continue
                    total_conc += _compute_concession_paise(gross_paise=gross - total_conc, concession=conc)
                total_conc = min(gross, total_conc)
                net = gross - total_conc

                lines_to_create.append(
                    InvoiceLine(
                        fee_head=item.fee_head,
                        amount_paise=gross,
                        concession_paise=total_conc,
                        net_paise=net,
                    )
                )
                invoice_total += net

            initial_status = InvoiceStatus.OVERDUE if due_date < today else InvoiceStatus.UNPAID
            if invoice_total == 0:
                initial_status = InvoiceStatus.WAIVED

            invoice = Invoice.objects.create(
                student=student,
                academic_year=academic_year,
                fee_structure_version=fee_structure,
                instalment_sequence=seq,
                due_date=due_date,
                total_paise=invoice_total,
                late_fee_paise=0,
                status=initial_status,
            )
            for line in lines_to_create:
                line.invoice = invoice
            InvoiceLine.objects.bulk_create(lines_to_create)
            created_count += 1

    log_activity(
        actor=user,
        action=ActionChoices.LEDGER_GENERATED,
        module=ModuleChoices.FEES,
        entity_type='FeeStructure',
        entity_id=str(fee_structure.id),
        entity_display=str(fee_structure),
        description=f"Generated {created_count} invoice(s) for {academic_class} ({academic_year.name}); skipped {skipped_count}.",
        metadata={
            'academic_year_id': str(academic_year.id),
            'class_id': str(academic_class.id),
            'created_invoices': created_count,
            'skipped_existing': skipped_count,
        },
    )
    return {
        'created_invoices': created_count,
        'skipped_existing': skipped_count,
        'fee_structure_version': fee_structure.version,
    }


@transaction.atomic
def generate_ledger_for_school(*, academic_year_id, user) -> dict:
    """
    Generates invoices for every class in the selected academic year that has an active FeeStructure.
    Classes without an active FeeStructure are skipped gracefully.
    """
    academic_year = get_object_or_404(AcademicYear, id=academic_year_id)
    classes = list(AcademicClass.objects.filter(academic_year=academic_year).select_related('class_grade'))

    classes_processed = 0
    classes_skipped = 0
    skipped_class_names = []
    total_created = 0
    total_skipped_existing = 0

    for cls in classes:
        has_active = FeeStructure.objects.filter(
            academic_year=academic_year, class_obj=cls, is_active=True
        ).exists()
        if not has_active:
            classes_skipped += 1
            skipped_class_names.append(cls.class_grade.name)
            continue
        res = generate_ledger_for_class(class_id=cls.id, academic_year_id=academic_year.id, user=user)
        classes_processed += 1
        total_created += res['created_invoices']
        total_skipped_existing += res['skipped_existing']

    return {
        'classes_processed': classes_processed,
        'classes_skipped': classes_skipped,
        'skipped_class_names': skipped_class_names,
        'created_invoices': total_created,
        'skipped_existing': total_skipped_existing,
    }


# ==============================================================================
# 5. Invoice Actions (Cancel, Late Fee, Concession, Waiver)
# ==============================================================================

@transaction.atomic
def cancel_invoice(*, invoice: Invoice, reason: str, user) -> Invoice:
    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Only UNPAID or OVERDUE invoices can be cancelled.")
    if inv.paid_paise > 0 or inv.waived_paise > 0:
        raise ValidationError("Cannot cancel an invoice that has payments or waivers.")
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError({"reason": "Cancellation reason is required."})

    inv.status = InvoiceStatus.CANCELLED
    inv.cancelled_reason = clean_reason
    inv.save(update_fields=['status', 'cancelled_reason'])

    log_activity(
        actor=user,
        action=ActionChoices.INVOICE_CANCELLED,
        module=ModuleChoices.FEES,
        entity_type='Invoice',
        entity_id=str(inv.id),
        entity_display=str(inv),
        description=f"Cancelled invoice for {inv.student.full_name} (Instalment #{inv.instalment_sequence}). Reason: {clean_reason}",
    )
    return inv


@transaction.atomic
def add_late_fee(*, invoice: Invoice, amount_paise: int, note: str = "", user) -> Invoice:
    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Late fees can only be added to UNPAID or OVERDUE invoices.")
    amt = int(amount_paise)
    if amt <= 0:
        raise ValidationError({"amount_paise": "Late fee amount must be greater than zero."})

    inv.late_fee_paise += amt
    inv.total_paise += amt
    inv.save(update_fields=['late_fee_paise', 'total_paise'])
    inv.refresh_cached_status()

    log_activity(
        actor=user,
        action=ActionChoices.INVOICE_LATE_FEE_ADDED,
        module=ModuleChoices.FEES,
        entity_type='Invoice',
        entity_id=str(inv.id),
        entity_display=str(inv),
        description=f"Added late fee of {amt} paise to invoice {inv.id}. {note}".strip(),
        metadata={'amount_paise': amt, 'note': note},
    )
    return inv


@transaction.atomic
def apply_concession_to_invoice(*, invoice: Invoice, fee_head: Optional[FeeHead], concession_type: str, value: int, reason: str, user) -> Concession:
    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Concessions cannot be applied to FULLY_PAID, WAIVED, or CANCELLED invoices.")
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError({"reason": "Concession reason is required."})

    if concession_type == ConcessionType.PERCENTAGE and not (0 < int(value) <= 10000):
        raise ValidationError({"value": "Percentage basis points must be between 1 and 10000."})
    if concession_type == ConcessionType.FIXED and int(value) <= 0:
        raise ValidationError({"value": "Fixed concession amount must be greater than zero."})

    concession = Concession.objects.create(
        student=inv.student,
        academic_year=inv.academic_year,
        fee_head=fee_head,
        type=concession_type,
        value=0 if concession_type == ConcessionType.FULL_EXEMPTION else int(value),
        instalment_sequence=inv.instalment_sequence,
        reason=clean_reason,
        applied_by=user,
    )

    lines = list(inv.lines.all())
    if fee_head is None:
        # Deduct from complete invoice total (Admission + Development + ... - Concession)
        current_net_total = sum(l.net_paise for l in lines) + inv.late_fee_paise - inv.concession_paise
        if current_net_total <= 0:
            raise ValidationError("Invoice has no remaining balance to apply concession.")
        delta = _compute_concession_paise(gross_paise=current_net_total, concession=concession)
        inv.concession_paise += delta
        inv.total_paise = max(0, sum(l.net_paise for l in lines) + inv.late_fee_paise - inv.concession_paise)
        inv.save(update_fields=['concession_paise', 'total_paise'])
    else:
        remaining_fixed = int(value) if concession_type == ConcessionType.FIXED else 0
        for line in lines:
            if line.fee_head_id != fee_head.id:
                continue
            if line.net_paise <= 0:
                continue
            if concession_type == ConcessionType.FIXED:
                delta = min(line.net_paise, remaining_fixed)
                remaining_fixed -= delta
            else:
                delta = _compute_concession_paise(gross_paise=line.net_paise, concession=concession)
            line.concession_paise += delta
            line.net_paise -= delta
            line.save(update_fields=['concession_paise', 'net_paise'])

        inv.total_paise = max(0, sum(l.net_paise for l in lines) + inv.late_fee_paise - inv.concession_paise)
        inv.save(update_fields=['total_paise'])

    inv.refresh_cached_status()

    log_activity(
        actor=user,
        action=ActionChoices.CONCESSION_APPLIED,
        module=ModuleChoices.FEES,
        entity_type='Concession',
        entity_id=str(concession.id),
        entity_display=f"{inv.student.admission_number} - {concession_type}",
        description=f"Applied {concession_type} concession on invoice {inv.id}. Reason: {clean_reason}",
    )
    return concession


@transaction.atomic
def revoke_concession(*, concession: Concession, reason: str, user) -> Concession:
    if concession.revoked_at is not None:
        raise ValidationError("Concession is already revoked.")
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError({"reason": "Revocation reason is required."})

    concession.revoked_at = timezone.now()
    concession.revoked_reason = clean_reason
    concession.save(update_fields=['revoked_at', 'revoked_reason'])

    log_activity(
        actor=user,
        action=ActionChoices.CONCESSION_REVOKED,
        module=ModuleChoices.FEES,
        entity_type='Concession',
        entity_id=str(concession.id),
        entity_display=f"{concession.student.admission_number} - {concession.type}",
        description=f"Revoked concession {concession.id}. Reason: {clean_reason}",
    )
    return concession


@transaction.atomic
def apply_waiver(*, invoice: Invoice, amount_paise: int, reason: str, user) -> Waiver:
    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Waivers can only be applied to UNPAID or OVERDUE invoices.")
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError({"reason": "Waiver reason is required."})

    amt = int(amount_paise)
    if amt <= 0:
        raise ValidationError({"amount_paise": "Waiver amount must be positive."})
    outstanding = inv.outstanding_paise
    if amt > outstanding:
        raise ValidationError({"amount_paise": f"Waiver ({amt} paise) cannot exceed outstanding balance ({outstanding} paise)."})

    waiver = Waiver.objects.create(
        invoice=inv,
        amount_paise=amt,
        reason=clean_reason,
        applied_by=user,
    )
    inv.refresh_cached_status()

    log_activity(
        actor=user,
        action=ActionChoices.WAIVER_APPLIED,
        module=ModuleChoices.FEES,
        entity_type='Waiver',
        entity_id=str(waiver.id),
        entity_display=f"{inv.student.admission_number} - {amt} paise",
        description=f"Applied waiver of {amt} paise to invoice {inv.id}. Reason: {clean_reason}",
    )
    return waiver


# ==============================================================================
# 6. Receipt Sequence & Issuing
# ==============================================================================

def _issue_receipt_for_payment(*, payment: Payment, invoice: Invoice, actor=None) -> Receipt:
    ay = invoice.academic_year
    seq_obj, _ = ReceiptSequence.objects.select_for_update().get_or_create(academic_year=ay)
    seq_obj.last_value += 1
    seq_obj.save(update_fields=['last_value'])

    year_prefix = str(ay.start_date.year)
    receipt_number = f"REC-{year_prefix}-{seq_obj.last_value:06d}"

    rendered_html = render_receipt_html(
        receipt_number=receipt_number,
        payment=payment,
        invoice=invoice,
    )

    receipt = Receipt.objects.create(
        payment=payment,
        receipt_number=receipt_number,
        academic_year=ay,
        rendered_html=rendered_html,
    )

    log_activity(
        actor=actor,
        action=ActionChoices.RECEIPT_ISSUED,
        module=ModuleChoices.FEES,
        entity_type='Receipt',
        entity_id=str(receipt.id),
        entity_display=receipt_number,
        description=f"Issued receipt {receipt_number} for payment {payment.id}.",
    )
    return receipt


# ==============================================================================
# 7. Payment Application (Manual & Online, No Partial, No Reversal)
# ==============================================================================

@transaction.atomic
def record_manual_payment(
    *,
    invoice: Invoice,
    method: str,
    reference: str = "",
    paid_at=None,
    note: str = "",
    proof_file=None,
    user,
    supplied_amount_paise: Optional[int] = None,
) -> tuple[Payment, Receipt]:
    """
    Records an immutable full manual payment under row-level lock.
    Partial payments are strictly forbidden: amount is always the exact invoice outstanding.
    """
    valid_manual_methods = {
        PaymentMethod.CASH,
        PaymentMethod.CHEQUE,
        PaymentMethod.UPI_OFFLINE,
        PaymentMethod.BANK_TRANSFER,
        PaymentMethod.DD,
    }
    if method not in valid_manual_methods:
        raise ValidationError({"method": f"Invalid manual payment method '{method}'."})

    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Payments can only be recorded on UNPAID or OVERDUE invoices.")

    outstanding = inv.outstanding_paise
    if outstanding <= 0:
        raise ValidationError("Invoice has zero outstanding balance.")

    if supplied_amount_paise is not None and int(supplied_amount_paise) != outstanding:
        raise ValidationError({
            "amount_paise": f"Partial or non-exact payments are not allowed. Expected exact outstanding amount: {outstanding} paise."
        })

    payment = Payment.objects.create(
        invoice=inv,
        student=inv.student,
        amount_paise=outstanding,
        method=method,
        reference=(reference or "").strip(),
        paid_at=paid_at or timezone.now(),
        recorded_by=user,
        note=(note or "").strip(),
        proof_file=proof_file,
        provider=PaymentProviderType.MANUAL,
        provider_payment_id=None,
    )
    inv.refresh_cached_status()
    receipt = _issue_receipt_for_payment(payment=payment, invoice=inv, actor=user)

    log_activity(
        actor=user,
        action=ActionChoices.PAYMENT_MANUAL_RECORDED,
        module=ModuleChoices.FEES,
        entity_type='Payment',
        entity_id=str(payment.id),
        entity_display=f"{receipt.receipt_number} ({outstanding} paise)",
        description=f"Recorded manual {method} payment of {outstanding} paise for {inv.student.full_name}.",
    )
    return payment, receipt


@transaction.atomic
def initiate_online_payment(*, invoice: Invoice, user) -> dict:
    """
    Creates an INITIATED PaymentAttempt for full invoice outstanding via active PaymentProvider.
    """
    inv = Invoice.objects.select_for_update().get(id=invoice.id)
    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Online payment is only available for UNPAID or OVERDUE invoices.")

    outstanding = inv.outstanding_paise
    if outstanding <= 0:
        raise ValidationError("Invoice has zero outstanding balance.")

    provider = get_payment_provider()
    order_res = provider.create_order(
        invoice=inv,
        amount_paise=outstanding,
        student=inv.student,
        metadata={'invoice_id': str(inv.id), 'user_id': str(user.id)},
    )
    provider_order_id = order_res['provider_order_id']
    provider_enum = PaymentProviderType.MOCK if provider.__class__.__name__ == 'MockProvider' else PaymentProviderType.RAZORPAY

    attempt = PaymentAttempt.objects.create(
        invoice=inv,
        student=inv.student,
        amount_paise=outstanding,
        provider=provider_enum,
        provider_order_id=provider_order_id,
        status=PaymentAttemptStatus.INITIATED,
        created_by_user=user,
    )

    log_activity(
        actor=user,
        action=ActionChoices.PAYMENT_ATTEMPT_INITIATED,
        module=ModuleChoices.FEES,
        entity_type='PaymentAttempt',
        entity_id=str(attempt.id),
        entity_display=provider_order_id,
        description=f"Initiated online payment attempt {provider_order_id} for {outstanding} paise.",
    )
    return {
        'attempt': attempt,
        'provider_order_id': provider_order_id,
        'client_payload': order_res['client_payload'],
    }


@transaction.atomic
def _finalize_online_payment_locked(*, provider_order_id: str, provider_payment_id: str, actor_user=None) -> tuple[Payment, Receipt, PaymentAttempt]:
    """
    Idempotent finalization of an online payment under row-level locks on Invoice and PaymentAttempt.
    Guarantees exactly one Payment and one Receipt even when confirm + webhook race.
    """
    attempt = PaymentAttempt.objects.select_for_update().get(provider_order_id=provider_order_id)
    inv = Invoice.objects.select_for_update().get(id=attempt.invoice_id)

    # 1. Idempotent check by provider_payment_id
    existing_payment = Payment.objects.filter(provider_payment_id=provider_payment_id).first()
    if existing_payment:
        if attempt.status == PaymentAttemptStatus.INITIATED:
            attempt.status = PaymentAttemptStatus.SUCCESS
            attempt.completed_at = timezone.now()
            attempt.linked_payment = existing_payment
            attempt.save(update_fields=['status', 'completed_at', 'linked_payment'])
        return existing_payment, existing_payment.receipt, attempt

    # 2. Idempotent check if attempt already succeeded
    if attempt.status == PaymentAttemptStatus.SUCCESS and attempt.linked_payment_id:
        p = attempt.linked_payment
        return p, p.receipt, attempt

    if attempt.status in (PaymentAttemptStatus.FAILED, PaymentAttemptStatus.ABANDONED):
        raise ValidationError(f"Payment attempt is in terminal state '{attempt.status}'.")

    eff = inv.compute_effective_status()
    if eff not in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
        raise ValidationError("Invoice is no longer payable.")

    outstanding = inv.outstanding_paise
    if attempt.amount_paise != outstanding:
        raise ValidationError("Payment attempt amount does not match current invoice outstanding.")

    recorder = actor_user or attempt.created_by_user
    payment = Payment.objects.create(
        invoice=inv,
        student=inv.student,
        amount_paise=outstanding,
        method=PaymentMethod.ONLINE,
        reference=provider_payment_id,
        paid_at=timezone.now(),
        recorded_by=recorder,
        note="Online portal payment",
        provider=attempt.provider,
        provider_payment_id=provider_payment_id,
    )
    inv.refresh_cached_status()
    receipt = _issue_receipt_for_payment(payment=payment, invoice=inv, actor=recorder)

    attempt.status = PaymentAttemptStatus.SUCCESS
    attempt.completed_at = timezone.now()
    attempt.linked_payment = payment
    attempt.save(update_fields=['status', 'completed_at', 'linked_payment'])

    log_activity(
        actor=recorder,
        action=ActionChoices.PAYMENT_ATTEMPT_COMPLETED,
        module=ModuleChoices.FEES,
        entity_type='PaymentAttempt',
        entity_id=str(attempt.id),
        entity_display=provider_order_id,
        description=f"Completed online payment {provider_payment_id} for {outstanding} paise.",
    )
    return payment, receipt, attempt


@transaction.atomic
def fail_online_payment_attempt(*, provider_order_id: str, failure_reason: str = "Payment failed at gateway", actor_user=None) -> PaymentAttempt:
    attempt = PaymentAttempt.objects.select_for_update().get(provider_order_id=provider_order_id)
    if attempt.status == PaymentAttemptStatus.SUCCESS:
        return attempt
    if attempt.status == PaymentAttemptStatus.FAILED:
        return attempt

    attempt.status = PaymentAttemptStatus.FAILED
    attempt.completed_at = timezone.now()
    attempt.failure_reason = (failure_reason or "Payment failed")[:255]
    attempt.save(update_fields=['status', 'completed_at', 'failure_reason'])

    log_activity(
        actor=actor_user or attempt.created_by_user,
        action=ActionChoices.PAYMENT_ATTEMPT_FAILED,
        module=ModuleChoices.FEES,
        entity_type='PaymentAttempt',
        entity_id=str(attempt.id),
        entity_display=provider_order_id,
        description=f"Online payment attempt {provider_order_id} failed: {attempt.failure_reason}",
    )
    return attempt


def confirm_online_payment(*, invoice: Invoice, provider_order_id: str, provider_payment_id: str, signature: str, user) -> tuple[Payment, Receipt, PaymentAttempt]:
    provider = get_payment_provider()
    verification = provider.verify_payment(
        provider_order_id=provider_order_id,
        provider_payment_id=provider_payment_id,
        signature=signature,
    )
    if not verification.get('ok'):
        raise ValidationError({"signature": verification.get('reason', 'Invalid payment signature.')})

    attempt = get_object_or_404(PaymentAttempt, provider_order_id=provider_order_id, invoice=invoice)
    return _finalize_online_payment_locked(
        provider_order_id=attempt.provider_order_id,
        provider_payment_id=provider_payment_id,
        actor_user=user,
    )


def process_payment_webhook(*, headers: dict, raw_body: bytes) -> dict:
    provider = get_payment_provider()
    verification = provider.verify_webhook(headers=headers, raw_body=raw_body)
    if not verification.get('ok'):
        raise ValidationError({"webhook": verification.get('reason', 'Webhook signature verification failed.')})

    event_name = verification.get('event')
    payment_data = verification.get('payment', {})
    provider_order_id = payment_data.get('provider_order_id')
    provider_payment_id = payment_data.get('provider_payment_id')

    log_activity(
        actor=None,
        action=ActionChoices.WEBHOOK_RECEIVED,
        module=ModuleChoices.FEES,
        entity_type='PaymentAttempt',
        entity_display=str(provider_order_id or ''),
        description=f"Received payment webhook '{event_name}' for order {provider_order_id}.",
    )

    if not provider_order_id or not provider_payment_id:
        raise ValidationError({"webhook": "Missing provider_order_id or provider_payment_id in webhook payload."})

    payment, receipt, attempt = _finalize_online_payment_locked(
        provider_order_id=provider_order_id,
        provider_payment_id=provider_payment_id,
        actor_user=None,
    )

    log_activity(
        actor=None,
        action=ActionChoices.WEBHOOK_PROCESSED,
        module=ModuleChoices.FEES,
        entity_type='Payment',
        entity_id=str(payment.id),
        entity_display=receipt.receipt_number,
        description=f"Processed webhook for order {provider_order_id} -> payment {payment.id}.",
    )
    return {'payment_id': str(payment.id), 'receipt_number': receipt.receipt_number, 'attempt_id': str(attempt.id)}
