from django.contrib import admin
from .models import (
    ExamType,
    Exam,
    ExamSubjectSchedule,
    GradeScheme,
    GradeSchemeEntry,
    StudentMark,
    ExamSectionPublication,
    ReportCard,
)

admin.site.register(ExamType)
admin.site.register(Exam)
admin.site.register(ExamSubjectSchedule)
admin.site.register(GradeScheme)
admin.site.register(GradeSchemeEntry)
admin.site.register(StudentMark)
admin.site.register(ExamSectionPublication)
admin.site.register(ReportCard)
