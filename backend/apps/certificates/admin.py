from django.contrib import admin
from .models import (
    CertificateType,
    CertificateTemplate,
    CertificateTemplateVersion,
    CertificateNumberSequence,
    Certificate,
    CertificateRequest,
)

admin.site.register(CertificateType)
admin.site.register(CertificateTemplate)
admin.site.register(CertificateTemplateVersion)
admin.site.register(CertificateNumberSequence)
admin.site.register(Certificate)
admin.site.register(CertificateRequest)
