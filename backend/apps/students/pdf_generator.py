import io
import os
import re
from django.conf import settings
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    HRFlowable
)


def render_certificate_pdf(
    *,
    school_profile,
    template,
    placeholder_values,
    issue_date_str
):
    """
    Generate professional certificate PDF bytes using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Custom styles
    school_title_style = ParagraphStyle(
        'SchoolTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=1, # Center
        textColor=colors.HexColor('#1E293B')
    )

    school_meta_style = ParagraphStyle(
        'SchoolMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        alignment=1,
        textColor=colors.HexColor('#475569')
    )

    cert_heading_style = ParagraphStyle(
        'CertHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        alignment=1,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=4
    )

    cert_subheading_style = ParagraphStyle(
        'CertSubheading',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=14
    )

    body_style = ParagraphStyle(
        'CertBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=20,
        alignment=4, # Justify
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=12
    )

    footer_style = ParagraphStyle(
        'CertFooter',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=12,
        alignment=1,
        textColor=colors.HexColor('#94A3B8')
    )

    sig_title_style = ParagraphStyle(
        'SigTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#1E293B')
    )

    def replace_tokens(text):
        if not text:
            return ""
        for key, val in placeholder_values.items():
            pattern = rf'\{{\{{\s*{key}\s*\}}\}}'
            text = re.sub(pattern, str(val), text)
        return text

    elements = []

    # 1. School Header Block
    header_data = []
    logo_flowable = None
    if template.include_school_logo and school_profile and school_profile.logo:
        try:
            with school_profile.logo.open('rb') as logo_file:
                logo_bytes = io.BytesIO(logo_file.read())
            logo_flowable = Image(logo_bytes, width=1.1 * inch, height=1.1 * inch)
        except Exception:
            logo_flowable = None

    school_name = school_profile.name if school_profile else "School ERP Academy"
    school_address = school_profile.address if school_profile else ""
    school_contact = f"Tel: {school_profile.contact_number} | Email: {school_profile.email}" if school_profile else ""

    school_info_paras = [
        Paragraph(school_name.upper(), school_title_style),
        Spacer(1, 3),
        Paragraph(school_address, school_meta_style),
        Paragraph(school_contact, school_meta_style)
    ]

    if logo_flowable:
        header_table = Table([[logo_flowable, school_info_paras]], colWidths=[1.3 * inch, 5.7 * inch])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),
        ]))
        elements.append(header_table)
    else:
        elements.extend(school_info_paras)

    elements.append(Spacer(1, 12))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#3B82F6'), spaceAfter=14))

    # 2. Certificate Heading & Subheading
    rendered_heading = replace_tokens(template.heading)
    rendered_subheading = replace_tokens(template.subheading)

    elements.append(Paragraph(rendered_heading, cert_heading_style))
    if rendered_subheading:
        elements.append(Paragraph(rendered_subheading, cert_subheading_style))
    else:
        elements.append(Spacer(1, 8))

    # 3. Metadata Bar (Date & Admission No)
    meta_row = [
        Paragraph(f"<b>Issue Date:</b> {issue_date_str}", styles['Normal']),
        Paragraph(f"<b>Admission No:</b> {placeholder_values.get('admission_number', 'N/A')}", ParagraphStyle('RightMeta', parent=styles['Normal'], alignment=2))
    ]
    meta_table = Table([meta_row], colWidths=[3.5 * inch, 3.5 * inch])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 16))

    # 4. Body Content (support paragraphs separated by newlines)
    rendered_body = replace_tokens(template.body_content)
    paragraphs = [p.strip() for p in rendered_body.split('\n') if p.strip()]
    for p_text in paragraphs:
        elements.append(Paragraph(p_text, body_style))
        elements.append(Spacer(1, 6))

    elements.append(Spacer(1, 24))

    # 5. Signature Section
    sig_line = HRFlowable(width="80%", thickness=1, color=colors.HexColor('#64748B'), spaceAfter=4)
    sig_box = [
        sig_line,
        Paragraph(template.signature_title, sig_title_style),
        Paragraph(school_name, school_meta_style)
    ]
    sig_table = Table([['', sig_box]], colWidths=[4.2 * inch, 2.8 * inch])
    sig_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
    ]))
    elements.append(sig_table)

    # 6. Footer Content
    if template.footer_content:
        elements.append(Spacer(1, 20))
        rendered_footer = replace_tokens(template.footer_content)
        elements.append(Paragraph(rendered_footer, footer_style))

    # Build document
    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()

