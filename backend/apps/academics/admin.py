from django.contrib import admin
from .models import (
    AcademicYear,
    AcademicTerm,
    ClassGrade,
    AcademicClass,
    Section,
    Subject,
    ClassSubject
)


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    ordering = ('-start_date',)


@admin.register(AcademicTerm)
class AcademicTermAdmin(admin.ModelAdmin):
    list_display = ('name', 'academic_year', 'start_date', 'end_date', 'display_order')
    list_filter = ('academic_year',)
    search_fields = ('name', 'academic_year__name')
    ordering = ('academic_year', 'display_order', 'start_date')


@admin.register(ClassGrade)
class ClassGradeAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_order', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    ordering = ('display_order', 'name')


@admin.register(AcademicClass)
class AcademicClassAdmin(admin.ModelAdmin):
    list_display = ('class_grade', 'academic_year', 'created_at')
    list_filter = ('academic_year', 'class_grade')
    search_fields = ('class_grade__name', 'academic_year__name')


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'academic_class', 'created_at')
    list_filter = ('academic_class__academic_year', 'academic_class__class_grade')
    search_fields = ('name', 'academic_class__class_grade__name')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')
    ordering = ('name',)


@admin.register(ClassSubject)
class ClassSubjectAdmin(admin.ModelAdmin):
    list_display = ('academic_class', 'subject', 'subject_type', 'display_order', 'is_active')
    list_filter = ('subject_type', 'is_active', 'academic_class__academic_year')
    search_fields = ('subject__name', 'subject__code', 'academic_class__class_grade__name')
    ordering = ('academic_class', 'display_order', 'subject__name')

