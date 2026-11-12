from django.contrib import admin
from .models import Student, StudentEnrolment, StudentDocument


class StudentEnrolmentInline(admin.TabularInline):
    model = StudentEnrolment
    extra = 0
    fields = ('academic_year', 'academic_class', 'section', 'roll_number', 'status', 'enrolment_date')
    readonly_fields = ('created_at',)


class StudentDocumentInline(admin.TabularInline):
    model = StudentDocument
    extra = 0
    fields = ('title', 'document_type', 'file', 'original_filename', 'uploaded_at')
    readonly_fields = ('original_filename', 'uploaded_at')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('admission_number', 'first_name', 'last_name', 'gender', 'date_of_birth', 'status', 'created_at')
    list_filter = ('status', 'gender', 'blood_group')
    search_fields = ('admission_number', 'first_name', 'last_name', 'email', 'mobile_number')
    ordering = ('last_name', 'first_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [StudentEnrolmentInline, StudentDocumentInline]

    fieldsets = (
        ('Identification', {'fields': ('id', 'admission_number', 'status', 'photo')}),
        ('Personal Details', {'fields': ('first_name', 'middle_name', 'last_name', 'date_of_birth', 'gender', 'blood_group')}),
        ('Contact Information', {'fields': ('email', 'mobile_number')}),
        ('Residential Address', {'fields': ('address_line1', 'address_line2', 'city', 'state', 'postal_code')}),
        ('Emergency Contact', {'fields': ('emergency_contact_name', 'emergency_contact_number')}),
        ('System Metadata', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(StudentEnrolment)
class StudentEnrolmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'academic_year', 'academic_class', 'section', 'roll_number', 'status', 'enrolment_date')
    list_filter = ('status', 'academic_year', 'academic_class__class_grade')
    search_fields = ('student__admission_number', 'student__first_name', 'student__last_name', 'roll_number')
    ordering = ('-academic_year__start_date', 'academic_class', 'section')


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'document_type', 'original_filename', 'file_size', 'uploaded_at')
    list_filter = ('document_type', 'uploaded_at')
    search_fields = ('title', 'original_filename', 'student__admission_number', 'student__first_name', 'student__last_name')
    ordering = ('-uploaded_at',)

