import csv
from io import StringIO
from django.db.models import Sum
from django.utils import timezone

from .models import (
    Invoice,
    InvoiceStatus,
    Concession,
    Waiver,
    Payment,
    PaymentAttempt,
    Receipt,
)
from .pdf import format_paise


def _apply_common_date_and_year_filters(qs, params, date_field='created_at'):
    ay_id = params.get('academic_year')
    if ay_id:
        if qs.model is Payment or qs.model is Waiver:
            qs = qs.filter(invoice__academic_year_id=ay_id)
        else:
            qs = qs.filter(academic_year_id=ay_id)
    date_from = params.get('date_from')
    if date_from:
        qs = qs.filter(**{f"{date_field}__date__gte": date_from})
    date_to = params.get('date_to')
    if date_to:
        qs = qs.filter(**{f"{date_field}__date__lte": date_to})
    return qs


def report_collection(params):
    qs = Payment.objects.select_related('student', 'invoice', 'invoice__academic_year')
    qs = _apply_common_date_and_year_filters(qs, params, date_field='paid_at')
    method = params.get('method')
    if method:
        qs = qs.filter(method=method)

    total_paise = int(qs.aggregate(total=Sum('amount_paise'))['total'] or 0)
    by_method = list(qs.values('method').annotate(total_paise=Sum('amount_paise')))
    rows = [
        {
            'payment_id': str(p.id),
            'student_name': p.student.full_name,
            'admission_number': p.student.admission_number,
            'instalment_sequence': p.invoice.instalment_sequence,
            'method': p.method,
            'provider': p.provider,
            'reference': p.reference,
            'amount_paise': p.amount_paise,
            'amount_formatted': format_paise(p.amount_paise),
            'paid_at': p.paid_at.isoformat(),
        }
        for p in qs[:500]
    ]
    return {
        'total_collected_paise': total_paise,
        'total_collected_formatted': format_paise(total_paise),
        'count': qs.count(),
        'by_method': by_method,
        'rows': rows,
    }


def report_outstanding(params):
    qs = Invoice.objects.exclude(status=InvoiceStatus.CANCELLED).select_related(
        'student', 'academic_year', 'fee_structure_version__class_obj__class_grade'
    ).prefetch_related('payments', 'waivers')
    if params.get('academic_year'):
        qs = qs.filter(academic_year_id=params.get('academic_year'))
    if params.get('class_id'):
        qs = qs.filter(fee_structure_version__class_obj_id=params.get('class_id'))

    rows = []
    total_outstanding_paise = 0
    for inv in qs:
        eff = inv.compute_effective_status()
        if eff in (InvoiceStatus.UNPAID, InvoiceStatus.OVERDUE):
            out = inv.outstanding_paise
            total_outstanding_paise += out
            rows.append({
                'invoice_id': str(inv.id),
                'student_id': str(inv.student_id),
                'student_name': inv.student.full_name,
                'admission_number': inv.student.admission_number,
                'class_name': inv.fee_structure_version.class_obj.class_grade.name,
                'instalment_sequence': inv.instalment_sequence,
                'due_date': str(inv.due_date),
                'status': eff,
                'total_paise': inv.total_paise,
                'outstanding_paise': out,
                'outstanding_formatted': format_paise(out),
            })
    return {
        'total_outstanding_paise': total_outstanding_paise,
        'total_outstanding_formatted': format_paise(total_outstanding_paise),
        'count': len(rows),
        'rows': rows,
    }


def report_defaulters(params):
    today = timezone.localdate()
    qs = Invoice.objects.exclude(status=InvoiceStatus.CANCELLED).filter(
        due_date__lt=today
    ).select_related(
        'student', 'academic_year', 'fee_structure_version__class_obj__class_grade'
    ).prefetch_related('payments', 'waivers')
    if params.get('academic_year'):
        qs = qs.filter(academic_year_id=params.get('academic_year'))

    rows = []
    total_overdue_paise = 0
    for inv in qs:
        eff = inv.compute_effective_status(today=today)
        if eff == InvoiceStatus.OVERDUE:
            out = inv.outstanding_paise
            total_overdue_paise += out
            rows.append({
                'invoice_id': str(inv.id),
                'student_id': str(inv.student_id),
                'student_name': inv.student.full_name,
                'admission_number': inv.student.admission_number,
                'class_name': inv.fee_structure_version.class_obj.class_grade.name,
                'instalment_sequence': inv.instalment_sequence,
                'due_date': str(inv.due_date),
                'days_overdue': (today - inv.due_date).days,
                'outstanding_paise': out,
                'outstanding_formatted': format_paise(out),
            })
    return {
        'total_overdue_paise': total_overdue_paise,
        'total_overdue_formatted': format_paise(total_overdue_paise),
        'count': len(rows),
        'rows': rows,
    }


def report_concessions(params):
    qs = Concession.objects.select_related('student', 'academic_year', 'fee_head', 'applied_by')
    qs = _apply_common_date_and_year_filters(qs, params, date_field='applied_at')
    rows = [
        {
            'id': str(c.id),
            'student_name': c.student.full_name,
            'admission_number': c.student.admission_number,
            'academic_year': c.academic_year.name,
            'fee_head': c.fee_head.name if c.fee_head else 'All Heads',
            'type': c.type,
            'value': c.value,
            'reason': c.reason,
            'is_active': c.is_active,
            'applied_at': c.applied_at.isoformat(),
        }
        for c in qs[:500]
    ]
    return {'count': qs.count(), 'rows': rows}


def report_waivers(params):
    qs = Waiver.objects.select_related('invoice__student', 'invoice__academic_year', 'applied_by')
    qs = _apply_common_date_and_year_filters(qs, params, date_field='applied_at')
    total_paise = int(qs.aggregate(total=Sum('amount_paise'))['total'] or 0)
    rows = [
        {
            'id': str(w.id),
            'invoice_id': str(w.invoice_id),
            'student_name': w.invoice.student.full_name,
            'admission_number': w.invoice.student.admission_number,
            'amount_paise': w.amount_paise,
            'amount_formatted': format_paise(w.amount_paise),
            'reason': w.reason,
            'applied_at': w.applied_at.isoformat(),
        }
        for w in qs[:500]
    ]
    return {
        'total_waived_paise': total_paise,
        'total_waived_formatted': format_paise(total_paise),
        'count': qs.count(),
        'rows': rows,
    }


def report_invoices(params):
    qs = Invoice.objects.select_related(
        'student', 'academic_year', 'fee_structure_version__class_obj__class_grade'
    ).prefetch_related('payments', 'waivers')
    if params.get('academic_year'):
        qs = qs.filter(academic_year_id=params.get('academic_year'))
    status_filter = (params.get('status') or '').strip().upper()
    rows = []
    for inv in qs[:500]:
        eff = inv.compute_effective_status()
        if status_filter and eff != status_filter:
            continue
        rows.append({
            'invoice_id': str(inv.id),
            'student_name': inv.student.full_name,
            'admission_number': inv.student.admission_number,
            'class_name': inv.fee_structure_version.class_obj.class_grade.name,
            'instalment_sequence': inv.instalment_sequence,
            'due_date': str(inv.due_date),
            'status': eff,
            'total_paise': inv.total_paise,
            'paid_paise': inv.paid_paise,
            'waived_paise': inv.waived_paise,
            'outstanding_paise': inv.outstanding_paise,
        })
    return {'count': len(rows), 'rows': rows}


def report_receipts(params):
    qs = Receipt.objects.select_related('payment__student', 'academic_year')
    qs = _apply_common_date_and_year_filters(qs, params, date_field='created_at')
    rows = [
        {
            'receipt_id': str(r.id),
            'receipt_number': r.receipt_number,
            'student_name': r.payment.student.full_name,
            'admission_number': r.payment.student.admission_number,
            'amount_paise': r.payment.amount_paise,
            'amount_formatted': format_paise(r.payment.amount_paise),
            'method': r.payment.method,
            'created_at': r.created_at.isoformat(),
        }
        for r in qs[:500]
    ]
    return {'count': qs.count(), 'rows': rows}


def report_payment_reconciliation(params):
    qs = PaymentAttempt.objects.select_related('student', 'invoice', 'linked_payment')
    qs = _apply_common_date_and_year_filters(qs, params, date_field='created_at')
    rows = [
        {
            'attempt_id': str(a.id),
            'provider': a.provider,
            'provider_order_id': a.provider_order_id,
            'student_name': a.student.full_name,
            'admission_number': a.student.admission_number,
            'amount_paise': a.amount_paise,
            'amount_formatted': format_paise(a.amount_paise),
            'status': a.status,
            'linked_payment_id': str(a.linked_payment_id) if a.linked_payment_id else None,
            'failure_reason': a.failure_reason,
            'created_at': a.created_at.isoformat(),
        }
        for a in qs[:500]
    ]
    return {'count': qs.count(), 'rows': rows}


def rows_to_csv(rows: list) -> str:
    if not rows:
        return ""
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
