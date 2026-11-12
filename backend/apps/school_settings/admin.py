from django.contrib import admin
from .models import (
    SchoolProfile,
    WorkingDay,
    AdmissionNumberConfig,
    RollNumberConfig,
    CertificateTemplate
)

admin.site.register(SchoolProfile)
admin.site.register(WorkingDay)
admin.site.register(AdmissionNumberConfig)
admin.site.register(RollNumberConfig)
admin.site.register(CertificateTemplate)

