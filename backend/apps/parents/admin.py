from django.contrib import admin
from .models import Family, Guardian, FamilyGuardian, StudentGuardian


class FamilyGuardianInline(admin.TabularInline):
    model = FamilyGuardian
    extra = 0
    raw_id_fields = ('guardian',)
    fields = ('guardian', 'is_primary', 'created_at')
    readonly_fields = ('created_at',)


class StudentGuardianInline(admin.TabularInline):
    model = StudentGuardian
    extra = 0
    raw_id_fields = ('student',)
    fields = ('student', 'relationship_type', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'family_label', 'primary_guardian', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('family_label', 'primary_guardian__full_name', 'primary_guardian__mobile_number')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [FamilyGuardianInline]


@admin.register(Guardian)
class GuardianAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'mobile_number', 'family', 'occupation', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('full_name', 'mobile_number', 'email', 'occupation')
    readonly_fields = ('id', 'created_at', 'updated_at')
    inlines = [StudentGuardianInline]


@admin.register(FamilyGuardian)
class FamilyGuardianAdmin(admin.ModelAdmin):
    list_display = ('family', 'guardian', 'is_primary', 'created_at')
    list_filter = ('is_primary',)
    search_fields = ('family__family_label', 'guardian__full_name')
    raw_id_fields = ('family', 'guardian')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(StudentGuardian)
class StudentGuardianAdmin(admin.ModelAdmin):
    list_display = ('student', 'guardian', 'relationship_type', 'created_at')
    list_filter = ('relationship_type',)
    search_fields = ('student__first_name', 'student__last_name', 'student__admission_number', 'guardian__full_name')
    raw_id_fields = ('student', 'guardian')
    readonly_fields = ('id', 'created_at', 'updated_at')
