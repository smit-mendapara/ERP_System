import html
from io import BytesIO
from xhtml2pdf import pisa
from school_settings.selectors import get_school_profile


def format_paise(amount_paise: int) -> str:
    """Format integer paise into Rs. X,XXX.XX string without float arithmetic."""
    amt = int(amount_paise or 0)
    sign = "-" if amt < 0 else ""
    amt = abs(amt)
    rupees = amt // 100
    paise = amt % 100
    return f"{sign}Rs. {rupees:,}.{paise:02d}"


def compile_html_to_pdf(rendered_html: str) -> bytes:
    """Compile HTML snapshot to PDF bytes using xhtml2pdf."""
    result_buffer = BytesIO()
    pisa_status = pisa.CreatePDF(
        src=rendered_html,
        dest=result_buffer,
        encoding='utf-8',
    )
    if pisa_status.err:
        raise RuntimeError(f"PDF generation failed with {pisa_status.err} error(s).")
    return result_buffer.getvalue()


def render_receipt_html(*, receipt_number: str, payment, invoice) -> str:
    """
    Build immutable HTML snapshot for a Fee Receipt at payment time.
    """
    school = get_school_profile()
    school_name = html.escape(school.name if school else "School ERP")
    school_address = html.escape(school.address if school else "")
    school_contact = html.escape(school.contact_number if school else "")
    school_email = html.escape(school.email if school else "")

    student = invoice.student
    student_name = html.escape(student.full_name)
    adm_no = html.escape(student.admission_number)
    ay_name = html.escape(invoice.academic_year.name)
    class_name = html.escape(str(invoice.fee_structure_version.class_obj.class_grade.name))

    lines_rows = ""
    for line in invoice.lines.select_related('fee_head').all():
        head_name = html.escape(line.fee_head.name)
        lines_rows += f"""
        <tr>
          <td>{head_name}</td>
          <td style="text-align:right;">{format_paise(line.amount_paise)}</td>
          <td style="text-align:right;">{format_paise(line.concession_paise)}</td>
          <td style="text-align:right;">{format_paise(line.net_paise)}</td>
        </tr>
        """

    if invoice.late_fee_paise > 0:
        lines_rows += f"""
        <tr>
          <td>Late Fee</td>
          <td style="text-align:right;">{format_paise(invoice.late_fee_paise)}</td>
          <td style="text-align:right;">Rs. 0.00</td>
          <td style="text-align:right;">{format_paise(invoice.late_fee_paise)}</td>
        </tr>
        """

    inv_concession = getattr(invoice, 'concession_paise', 0) or 0
    concession_row = ""
    if inv_concession > 0:
        concession_row = f"""
        <tr>
          <td colspan="3" style="text-align:right;"><strong>Concession Applied:</strong></td>
          <td style="text-align:right;">-{format_paise(inv_concession)}</td>
        </tr>
        """

    waived = invoice.waived_paise
    waiver_row = ""
    if waived > 0:
        waiver_row = f"""
        <tr>
          <td colspan="3" style="text-align:right;"><strong>Waivers Applied:</strong></td>
          <td style="text-align:right;">-{format_paise(waived)}</td>
        </tr>
        """

    paid_at_str = payment.paid_at.strftime("%d %b %Y, %I:%M %p") if payment.paid_at else ""
    ref_str = html.escape(payment.reference or "—")

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    @page {{ size: A4; margin: 18mm; }}
    body {{ font-family: Helvetica, Arial, sans-serif; font-size: 11px; color: #1e293b; }}
    .header {{ text-align: center; border-bottom: 2px solid #1e293b; padding-bottom: 10px; margin-bottom: 14px; }}
    .header h1 {{ margin: 0; font-size: 18px; color: #0f172a; }}
    .header p {{ margin: 2px 0; font-size: 10px; color: #475569; }}
    .title {{ text-align: center; font-size: 14px; font-weight: bold; letter-spacing: 1px; margin: 10px 0 14px 0; text-transform: uppercase; }}
    .meta-table {{ width: 100%; border-collapse: collapse; margin-bottom: 14px; }}
    .meta-table td {{ padding: 4px 6px; font-size: 11px; }}
    .items-table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
    .items-table th {{ background-color: #f1f5f9; border: 1px solid #cbd5e1; padding: 6px 8px; text-align: left; font-size: 10px; text-transform: uppercase; }}
    .items-table td {{ border: 1px solid #cbd5e1; padding: 6px 8px; font-size: 11px; }}
    .summary {{ margin-top: 14px; text-align: right; font-size: 12px; }}
    .footer {{ margin-top: 28px; border-top: 1px solid #cbd5e1; padding-top: 8px; font-size: 9px; color: #64748b; text-align: center; }}
  </style>
</head>
<body>
  <div class="header">
    <h1>{school_name}</h1>
    <p>{school_address}</p>
    <p>{school_contact} | {school_email}</p>
  </div>

  <div class="title">Official Fee Payment Receipt</div>

  <table class="meta-table">
    <tr>
      <td><strong>Receipt No:</strong> {html.escape(receipt_number)}</td>
      <td style="text-align:right;"><strong>Payment Date:</strong> {paid_at_str}</td>
    </tr>
    <tr>
      <td><strong>Student Name:</strong> {student_name}</td>
      <td style="text-align:right;"><strong>Admission No:</strong> {adm_no}</td>
    </tr>
    <tr>
      <td><strong>Class:</strong> {class_name}</td>
      <td style="text-align:right;"><strong>Academic Year:</strong> {ay_name}</td>
    </tr>
    <tr>
      <td><strong>Instalment:</strong> #{invoice.instalment_sequence} (Due {invoice.due_date})</td>
      <td style="text-align:right;"><strong>Method:</strong> {html.escape(payment.get_method_display())} | Ref: {ref_str}</td>
    </tr>
  </table>

  <table class="items-table">
    <thead>
      <tr>
        <th>Fee Head</th>
        <th style="text-align:right;">Gross</th>
        <th style="text-align:right;">Concession</th>
        <th style="text-align:right;">Net</th>
      </tr>
    </thead>
    <tbody>
      {lines_rows}
      {concession_row}
      {waiver_row}
      <tr>
        <td colspan="3" style="text-align:right;"><strong>Amount Paid:</strong></td>
        <td style="text-align:right;"><strong>{format_paise(payment.amount_paise)}</strong></td>
      </tr>
    </tbody>
  </table>

  <div class="summary">
    <strong>Invoice Status:</strong> {html.escape(invoice.effective_status)} &nbsp;|&nbsp; <strong>Outstanding Balance:</strong> {format_paise(invoice.outstanding_paise)}
  </div>

  <div class="footer">
    This is a computer-generated official fee receipt. Snapshot preserved at time of issue.
  </div>
</body>
</html>"""


def render_student_statement_html(*, student, academic_year, invoices) -> str:
    """Render HTML for a student's fee ledger statement."""
    school = get_school_profile()
    school_name = html.escape(school.name if school else "School ERP")

    rows = ""
    total_billed = 0
    total_paid = 0
    total_waived = 0
    total_outstanding = 0

    for inv in invoices:
        paid = inv.paid_paise
        waived = inv.waived_paise
        outstanding = inv.outstanding_paise
        eff = inv.effective_status
        if eff != 'CANCELLED':
            total_billed += int(inv.total_paise)
            total_paid += paid
            total_waived += waived
            total_outstanding += outstanding
        rows += f"""
        <tr>
          <td>Instalment #{inv.instalment_sequence}</td>
          <td>{inv.due_date}</td>
          <td>{eff}</td>
          <td style="text-align:right;">{format_paise(inv.total_paise)}</td>
          <td style="text-align:right;">{format_paise(waived)}</td>
          <td style="text-align:right;">{format_paise(paid)}</td>
          <td style="text-align:right;">{format_paise(outstanding)}</td>
        </tr>
        """

    ay_label = html.escape(academic_year.name if academic_year else "All Academic Years")
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    @page {{ size: A4; margin: 16mm; }}
    body {{ font-family: Helvetica, Arial, sans-serif; font-size: 11px; color: #1e293b; }}
    h1 {{ margin: 0 0 4px 0; font-size: 16px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th {{ background-color: #f1f5f9; border: 1px solid #cbd5e1; padding: 6px; text-align: left; font-size: 10px; }}
    td {{ border: 1px solid #cbd5e1; padding: 6px; font-size: 10px; }}
  </style>
</head>
<body>
  <h1>{school_name} — Student Fee Statement</h1>
  <p><strong>Student:</strong> {html.escape(student.full_name)} ({html.escape(student.admission_number)}) &nbsp;|&nbsp; <strong>Academic Year:</strong> {ay_label}</p>
  <table>
    <thead>
      <tr>
        <th>Instalment</th>
        <th>Due Date</th>
        <th>Status</th>
        <th style="text-align:right;">Total</th>
        <th style="text-align:right;">Waived</th>
        <th style="text-align:right;">Paid</th>
        <th style="text-align:right;">Outstanding</th>
      </tr>
    </thead>
    <tbody>
      {rows}
      <tr>
        <td colspan="3"><strong>Totals (Non-Cancelled)</strong></td>
        <td style="text-align:right;"><strong>{format_paise(total_billed)}</strong></td>
        <td style="text-align:right;"><strong>{format_paise(total_waived)}</strong></td>
        <td style="text-align:right;"><strong>{format_paise(total_paid)}</strong></td>
        <td style="text-align:right;"><strong>{format_paise(total_outstanding)}</strong></td>
      </tr>
    </tbody>
  </table>
</body>
</html>"""
