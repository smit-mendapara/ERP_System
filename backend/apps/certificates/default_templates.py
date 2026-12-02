"""
Default HTML templates and configurations for initial Certificate Types.
"""

BASE_CSS = """
<style>
    @page {
        size: a4 portrait;
        margin: 15mm 15mm 15mm 15mm;
        @bottom-right {
            content: "Page " counter(page) " of " counter(pages);
            font-size: 8pt;
            color: #64748b;
        }
    }
    body {
        font-family: Helvetica, Arial, sans-serif;
        color: #1e293b;
        margin: 0;
        padding: 24px;
        border: 4px double #4338ca;
        background: #ffffff;
    }
    .header {
        text-align: center;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 16px;
        margin-bottom: 24px;
    }
    .school-name {
        font-size: 22pt;
        font-weight: bold;
        color: #1e1b4b;
        text-transform: uppercase;
        margin-bottom: 6px;
    }
    .school-meta {
        font-size: 9pt;
        color: #475569;
        line-height: 1.4;
    }
    .cert-title-badge {
        text-align: center;
        margin: 20px 0;
    }
    .cert-title {
        display: inline-block;
        font-size: 16pt;
        font-weight: bold;
        color: #312e81;
        letter-spacing: 1px;
        text-transform: uppercase;
        border-bottom: 2px solid #4338ca;
        padding-bottom: 4px;
    }
    table, tr, td, th {
        border: none;
    }
    .cert-meta-row {
        margin-bottom: 20px;
        font-size: 10pt;
    }
    .cert-meta-table {
        width: 100%;
        border-collapse: collapse;
        border: none;
    }
    .cert-meta-table td {
        padding: 4px 0;
        border: none;
    }
    .content-body {
        font-size: 11pt;
        line-height: 2.0;
        text-align: justify;
        margin-bottom: 40px;
        border: none;
    }
    .highlight {
        font-weight: bold;
        color: #0f172a;
        text-decoration: underline;
    }
    .signatures-table {
        width: 100%;
        margin-top: 50px;
        margin-bottom: 30px;
        border: none;
    }
    .signature-box {
        text-align: center;
        width: 33%;
        vertical-align: bottom;
        border: none;
    }
    .sig-line {
        border-top: 1px solid #94a3b8;
        width: 80%;
        margin: 0 auto 8px auto;
    }
    .sig-label {
        font-size: 9pt;
        font-weight: bold;
        color: #334155;
    }
    .footer-verification {
        border-top: 1px dashed #cbd5e1;
        padding-top: 14px;
        font-size: 8pt;
        color: #64748b;
    }
    .verif-table {
        width: 100%;
    }
    .verif-qr {
        width: 85px;
        text-align: left;
    }
    .verif-info {
        vertical-align: middle;
    }
</style>
"""

DEFAULT_TC_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Transfer Certificate</title>
{BASE_CSS}
</head>
<body>
    <div class="header">
        <div class="school-name">{{{{ school.name }}}}</div>
        <div class="school-meta">
            {{{{ school.address }}}}<br>
            Phone: {{{{ school.contact_number }}}} | Email: {{{{ school.email }}}}
        </div>
    </div>

    <div class="cert-title-badge">
        <div class="cert-title">TRANSFER CERTIFICATE</div>
    </div>

    <div class="cert-meta-row">
        <table class="cert-meta-table">
            <tr>
                <td style="text-align: left;"><strong>Certificate No:</strong> {{{{ certificate.number }}}}</td>
                <td style="text-align: right;"><strong>Date of Issue:</strong> {{{{ certificate.issue_date }}}}</td>
            </tr>
            <tr>
                <td style="text-align: left;"><strong>Admission No:</strong> {{{{ student.admission_number }}}}</td>
                <td style="text-align: right;"><strong>Academic Year:</strong> {{{{ enrolment.academic_year }}}}</td>
            </tr>
        </table>
    </div>

    <div class="content-body">
        This is to certify that <span class="highlight">{{{{ student.full_name }}}}</span>, 
        bearing Admission Number <span class="highlight">{{{{ student.admission_number }}}}</span>, 
        Date of Birth <span class="highlight">{{{{ student.date_of_birth }}}}</span>, 
        was a bonafide student of this institution studying in Class <span class="highlight">{{{{ enrolment.class_name }}}}</span>, 
        Section <span class="highlight">{{{{ enrolment.section_name }}}}</span> with Roll Number <span class="highlight">{{{{ enrolment.roll_number }}}}</span>.
        <br><br>
        The student left this school on <span class="highlight">{{{{ custom.leaving_date }}}}</span> due to: <span class="highlight">{{{{ custom.reason_for_leaving }}}}</span>.
        All institutional dues have been satisfactorily settled up to the date of leaving.
        His / Her conduct and character during the tenure at the school were satisfactory.
    </div>

    <table class="signatures-table">
        <tr>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Prepared By</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Class Teacher</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Principal / Headmaster</div>
            </td>
        </tr>
    </table>

    <div class="footer-verification">
        <table class="verif-table">
            <tr>
                <td class="verif-qr">
                    <img src="{{{{ certificate.qr_code_data_uri }}}}" width="70" height="70" alt="QR Code" />
                </td>
                <td class="verif-info">
                    <strong>Institutional Document Verification:</strong><br>
                    Verification Code: <strong>{{{{ certificate.verification_code }}}}</strong><br>
                    Verify online at: {{{{ certificate.verification_url }}}}
                </td>
            </tr>
        </table>
    </div>
</body>
</html>
"""

DEFAULT_BONAFIDE_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Bonafide Certificate</title>
{BASE_CSS}
</head>
<body>
    <div class="header">
        <div class="school-name">{{{{ school.name }}}}</div>
        <div class="school-meta">
            {{{{ school.address }}}}<br>
            Phone: {{{{ school.contact_number }}}} | Email: {{{{ school.email }}}}
        </div>
    </div>

    <div class="cert-title-badge">
        <div class="cert-title">BONAFIDE CERTIFICATE</div>
    </div>

    <div class="cert-meta-row">
        <table class="cert-meta-table">
            <tr>
                <td style="text-align: left;"><strong>Certificate No:</strong> {{{{ certificate.number }}}}</td>
                <td style="text-align: right;"><strong>Date of Issue:</strong> {{{{ certificate.issue_date }}}}</td>
            </tr>
            <tr>
                <td style="text-align: left;"><strong>Admission No:</strong> {{{{ student.admission_number }}}}</td>
                <td style="text-align: right;">
                    {{% if certificate.valid_until %}}<strong>Valid Until:</strong> {{{{ certificate.valid_until }}}}{{% endif %}}
                </td>
            </tr>
        </table>
    </div>

    <div class="content-body">
        This is to certify that <span class="highlight">{{{{ student.full_name }}}}</span>, 
        son/daughter of institutional records, bearing Admission Number <span class="highlight">{{{{ student.admission_number }}}}</span> 
        and Date of Birth <span class="highlight">{{{{ student.date_of_birth }}}}</span>, 
        is a bonafide student of Class <span class="highlight">{{{{ enrolment.class_name }}}}</span>, 
        Section <span class="highlight">{{{{ enrolment.section_name }}}}</span> (Roll No: <span class="highlight">{{{{ enrolment.roll_number }}}}</span>) 
        of this institution during the academic year <span class="highlight">{{{{ enrolment.academic_year }}}}</span>.
        <br><br>
        This certificate is issued upon formal request for the purpose of: <span class="highlight">{{{{ custom.purpose }}}}</span>.
    </div>

    <table class="signatures-table">
        <tr>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Prepared By</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">School Seal</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Principal / Headmaster</div>
            </td>
        </tr>
    </table>

    <div class="footer-verification">
        <table class="verif-table">
            <tr>
                <td class="verif-qr">
                    <img src="{{{{ certificate.qr_code_data_uri }}}}" width="70" height="70" alt="QR Code" />
                </td>
                <td class="verif-info">
                    <strong>Document Verification:</strong><br>
                    Verification Code: <strong>{{{{ certificate.verification_code }}}}</strong><br>
                    Verify online at: {{{{ certificate.verification_url }}}}
                </td>
            </tr>
        </table>
    </div>
</body>
</html>
"""

DEFAULT_CHARACTER_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Character Certificate</title>
{BASE_CSS}
</head>
<body>
    <div class="header">
        <div class="school-name">{{{{ school.name }}}}</div>
        <div class="school-meta">
            {{{{ school.address }}}}<br>
            Phone: {{{{ school.contact_number }}}} | Email: {{{{ school.email }}}}
        </div>
    </div>

    <div class="cert-title-badge">
        <div class="cert-title">CHARACTER CERTIFICATE</div>
    </div>

    <div class="cert-meta-row">
        <table class="cert-meta-table">
            <tr>
                <td style="text-align: left;"><strong>Certificate No:</strong> {{{{ certificate.number }}}}</td>
                <td style="text-align: right;"><strong>Date of Issue:</strong> {{{{ certificate.issue_date }}}}</td>
            </tr>
            <tr>
                <td style="text-align: left;"><strong>Admission No:</strong> {{{{ student.admission_number }}}}</td>
                <td style="text-align: right;">
                    {{% if certificate.valid_until %}}<strong>Valid Until:</strong> {{{{ certificate.valid_until }}}}{{% endif %}}
                </td>
            </tr>
        </table>
    </div>

    <div class="content-body">
        This is to certify that <span class="highlight">{{{{ student.full_name }}}}</span>, 
        Admission Number <span class="highlight">{{{{ student.admission_number }}}}</span>, 
        has been a student of Class <span class="highlight">{{{{ enrolment.class_name }}}}</span>, 
        Section <span class="highlight">{{{{ enrolment.section_name }}}}</span> in this school during the academic session <span class="highlight">{{{{ enrolment.academic_year }}}}</span>.
        <br><br>
        To the best of our institutional knowledge, he/she bears a <span class="highlight">{{{{ custom.conduct_rating }}}}</span> moral character. 
        He/she has not taken part in any subversive or illicit activities during the tenure of study.
        We wish the student all success in future endeavors.
    </div>

    <table class="signatures-table">
        <tr>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Class Teacher</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">School Seal</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Principal</div>
            </td>
        </tr>
    </table>

    <div class="footer-verification">
        <table class="verif-table">
            <tr>
                <td class="verif-qr">
                    <img src="{{{{ certificate.qr_code_data_uri }}}}" width="70" height="70" alt="QR Code" />
                </td>
                <td class="verif-info">
                    <strong>Document Verification:</strong><br>
                    Verification Code: <strong>{{{{ certificate.verification_code }}}}</strong><br>
                    Verify online at: {{{{ certificate.verification_url }}}}
                </td>
            </tr>
        </table>
    </div>
</body>
</html>
"""

DEFAULT_MIGRATION_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Migration Certificate</title>
{BASE_CSS}
</head>
<body>
    <div class="header">
        <div class="school-name">{{{{ school.name }}}}</div>
        <div class="school-meta">
            {{{{ school.address }}}}<br>
            Phone: {{{{ school.contact_number }}}} | Email: {{{{ school.email }}}}
        </div>
    </div>

    <div class="cert-title-badge">
        <div class="cert-title">MIGRATION CERTIFICATE</div>
    </div>

    <div class="cert-meta-row">
        <table class="cert-meta-table">
            <tr>
                <td style="text-align: left;"><strong>Certificate No:</strong> {{{{ certificate.number }}}}</td>
                <td style="text-align: right;"><strong>Date of Issue:</strong> {{{{ certificate.issue_date }}}}</td>
            </tr>
            <tr>
                <td style="text-align: left;"><strong>Admission No:</strong> {{{{ student.admission_number }}}}</td>
                <td style="text-align: right;"><strong>Academic Year:</strong> {{{{ enrolment.academic_year }}}}</td>
            </tr>
        </table>
    </div>

    <div class="content-body">
        This institution has no objection to <span class="highlight">{{{{ student.full_name }}}}</span>, 
        son/daughter of official guardians, Admission Number <span class="highlight">{{{{ student.admission_number }}}}</span>, 
        migrating to and continuing studies under <span class="highlight">{{{{ custom.destination_board }}}}</span>.
        <br><br>
        The student was enrolled in Class <span class="highlight">{{{{ enrolment.class_name }}}}</span>, 
        Section <span class="highlight">{{{{ enrolment.section_name }}}}</span> during academic session <span class="highlight">{{{{ enrolment.academic_year }}}}</span>.
    </div>

    <table class="signatures-table">
        <tr>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Registrar</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">School Seal</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Principal</div>
            </td>
        </tr>
    </table>

    <div class="footer-verification">
        <table class="verif-table">
            <tr>
                <td class="verif-qr">
                    <img src="{{{{ certificate.qr_code_data_uri }}}}" width="70" height="70" alt="QR Code" />
                </td>
                <td class="verif-info">
                    <strong>Document Verification:</strong><br>
                    Verification Code: <strong>{{{{ certificate.verification_code }}}}</strong><br>
                    Verify online at: {{{{ certificate.verification_url }}}}
                </td>
            </tr>
        </table>
    </div>
</body>
</html>
"""

DEFAULT_CONDUCT_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Conduct Certificate</title>
{BASE_CSS}
</head>
<body>
    <div class="header">
        <div class="school-name">{{{{ school.name }}}}</div>
        <div class="school-meta">
            {{{{ school.address }}}}<br>
            Phone: {{{{ school.contact_number }}}} | Email: {{{{ school.email }}}}
        </div>
    </div>

    <div class="cert-title-badge">
        <div class="cert-title">CONDUCT CERTIFICATE</div>
    </div>

    <div class="cert-meta-row">
        <table class="cert-meta-table">
            <tr>
                <td style="text-align: left;"><strong>Certificate No:</strong> {{{{ certificate.number }}}}</td>
                <td style="text-align: right;"><strong>Date of Issue:</strong> {{{{ certificate.issue_date }}}}</td>
            </tr>
            <tr>
                <td style="text-align: left;"><strong>Admission No:</strong> {{{{ student.admission_number }}}}</td>
                <td style="text-align: right;">
                    {{% if certificate.valid_until %}}<strong>Valid Until:</strong> {{{{ certificate.valid_until }}}}{{% endif %}}
                </td>
            </tr>
        </table>
    </div>

    <div class="content-body">
        This is to certify that <span class="highlight">{{{{ student.full_name }}}}</span>, 
        student of Class <span class="highlight">{{{{ enrolment.class_name }}}}</span>, Section <span class="highlight">{{{{ enrolment.section_name }}}}</span> 
        during the academic session <span class="highlight">{{{{ enrolment.academic_year }}}}</span>, 
        has demonstrated commendable academic dedication and adherence to school discipline.
        <br><br>
        Remarks on conduct: <span class="highlight">{{{{ custom.conduct_remarks }}}}</span>.
    </div>

    <table class="signatures-table">
        <tr>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Discipline In-Charge</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Class Teacher</div>
            </td>
            <td class="signature-box">
                <div class="sig-line"></div>
                <div class="sig-label">Principal</div>
            </td>
        </tr>
    </table>

    <div class="footer-verification">
        <table class="verif-table">
            <tr>
                <td class="verif-qr">
                    <img src="{{{{ certificate.qr_code_data_uri }}}}" width="70" height="70" alt="QR Code" />
                </td>
                <td class="verif-info">
                    <strong>Document Verification:</strong><br>
                    Verification Code: <strong>{{{{ certificate.verification_code }}}}</strong><br>
                    Verify online at: {{{{ certificate.verification_url }}}}
                </td>
            </tr>
        </table>
    </div>
</body>
</html>
"""

SEEDED_TYPES = [
    {
        'code': 'TC',
        'display_name': 'Transfer Certificate',
        'validity_days': None,
        'max_per_student_lifetime': True,
        'allow_reissue_after_expiry': False,
        'allow_bulk_issue': False,
        'status_side_effect': 'STUDENT_LEFT',
        'requires_inputs': ['leaving_date', 'reason_for_leaving'],
        'sequence_prefix': 'TC',
        'sequence_padding': 4,
        'template_name': 'Standard Transfer Certificate',
        'html': DEFAULT_TC_HTML,
    },
    {
        'code': 'BONAFIDE',
        'display_name': 'Bonafide Certificate',
        'validity_days': 90,
        'max_per_student_lifetime': False,
        'allow_reissue_after_expiry': True,
        'allow_bulk_issue': True,
        'status_side_effect': 'NONE',
        'requires_inputs': ['purpose'],
        'sequence_prefix': 'BONAFIDE',
        'sequence_padding': 4,
        'template_name': 'Standard Bonafide Certificate',
        'html': DEFAULT_BONAFIDE_HTML,
    },
    {
        'code': 'CHARACTER',
        'display_name': 'Character Certificate',
        'validity_days': 180,
        'max_per_student_lifetime': False,
        'allow_reissue_after_expiry': True,
        'allow_bulk_issue': True,
        'status_side_effect': 'NONE',
        'requires_inputs': ['conduct_rating'],
        'sequence_prefix': 'CHAR',
        'sequence_padding': 4,
        'template_name': 'Standard Character Certificate',
        'html': DEFAULT_CHARACTER_HTML,
    },
    {
        'code': 'MIGRATION',
        'display_name': 'Migration Certificate',
        'validity_days': None,
        'max_per_student_lifetime': True,
        'allow_reissue_after_expiry': False,
        'allow_bulk_issue': True,
        'status_side_effect': 'NONE',
        'requires_inputs': ['destination_board'],
        'sequence_prefix': 'MIG',
        'sequence_padding': 4,
        'template_name': 'Standard Migration Certificate',
        'html': DEFAULT_MIGRATION_HTML,
    },
    {
        'code': 'CONDUCT',
        'display_name': 'Conduct Certificate',
        'validity_days': 180,
        'max_per_student_lifetime': False,
        'allow_reissue_after_expiry': True,
        'allow_bulk_issue': True,
        'status_side_effect': 'NONE',
        'requires_inputs': ['conduct_remarks'],
        'sequence_prefix': 'COND',
        'sequence_padding': 4,
        'template_name': 'Standard Conduct Certificate',
        'html': DEFAULT_CONDUCT_HTML,
    },
]


def ensure_seeded_certificate_types():
    from .models import CertificateType, CertificateTemplate, CertificateTemplateVersion
    for item in SEEDED_TYPES:
        cert_type, _ = CertificateType.objects.get_or_create(
            code=item['code'],
            defaults={
                'display_name': item['display_name'],
                'validity_days': item['validity_days'],
                'max_per_student_lifetime': item['max_per_student_lifetime'],
                'allow_reissue_after_expiry': item['allow_reissue_after_expiry'],
                'allow_bulk_issue': item['allow_bulk_issue'],
                'status_side_effect': item['status_side_effect'],
                'requires_inputs': item['requires_inputs'],
                'sequence_prefix': item['sequence_prefix'],
                'sequence_padding': item['sequence_padding'],
                'is_active': True,
            }
        )
        template, tmpl_created = CertificateTemplate.objects.get_or_create(
            certificate_type=cert_type,
            name=item['template_name'],
            defaults={'is_active': True}
        )
        if tmpl_created or not CertificateTemplateVersion.objects.filter(template=template).exists():
            CertificateTemplateVersion.objects.create(
                template=template,
                version_number=1,
                html_content=item['html'],
                note="Initial default system template"
            )

