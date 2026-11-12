from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth.models import Group
from .models import User, SchoolAdmin


class SchoolAdminCreationForm(UserCreationForm):
    """
    Dedicated creation form for School Admin accounts in Django Admin.
    Enforces required fields, applies Django password validation,
    and automatically associates the 'School Admin' role group.
    """
    email = forms.EmailField(required=True, help_text="Required. A valid email address for institutional communications.")
    first_name = forms.CharField(max_length=150, required=True, help_text="Administrator's given name.")
    last_name = forms.CharField(max_length=150, required=True, help_text="Administrator's surname/family name.")

    class Meta:
        model = SchoolAdmin
        fields = ('username', 'email', 'first_name', 'last_name')

    def save(self, commit=True):
        user = super().save(commit=False)
        # Guarantee School Admin is NOT given Django Admin or Superuser privileges
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
            school_admin_group, _ = Group.objects.get_or_create(name='School Admin')
            user.groups.add(school_admin_group)
        return user


class SchoolAdminChangeForm(UserChangeForm):
    """
    Editing form for existing School Admin accounts in Django Admin.
    Prevents accidental promotion to staff or superuser.
    """
    class Meta:
        model = SchoolAdmin
        fields = ('username', 'email', 'first_name', 'last_name', 'is_active')


@admin.register(SchoolAdmin)
class SchoolAdminAdmin(BaseUserAdmin):
    """
    Dedicated management interface for School Admins inside Django Admin.
    Exclusively accessible to Django Super Admin (is_superuser=True).
    """
    add_form = SchoolAdminCreationForm
    form = SchoolAdminChangeForm
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_active', 'date_joined')
    list_filter = ('is_active',)
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)
    readonly_fields = ('id', 'date_joined', 'last_login')
    filter_horizontal = ()

    fieldsets = (
        ('Account Credentials', {'fields': ('username', 'password')}),
        ('Personal Details', {'fields': ('first_name', 'last_name', 'email')}),
        ('Account Status', {'fields': ('is_active',)}),
        ('System Metadata', {'fields': ('id', 'date_joined', 'last_login')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'first_name', 'last_name', 'password1', 'password2'),
            'description': 'Create a new School Admin account. This user will log in via the React frontend and automatically receive the School Admin role.',
        }),
    )

    def get_fieldsets(self, request, obj=None):
        if not obj:
            return self.add_fieldsets
        return super().get_fieldsets(request, obj)

    def get_queryset(self, request):
        """Only display users who are School Admins and not superusers."""
        return super().get_queryset(request).filter(groups__name='School Admin', is_superuser=False)

    # STRICT ACCESS RESTRICTION: Exclusively accessible to Django Super Admin
    def has_module_permission(self, request):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

    def has_view_permission(self, request, obj=None):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

    def has_add_permission(self, request):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

    def has_change_permission(self, request, obj=None):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

    def has_delete_permission(self, request, obj=None):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

    def get_form(self, request, obj=None, **kwargs):
        """Use add_form for creation and change form for editing."""
        if obj is None:
            kwargs['form'] = self.add_form
        return super().get_form(request, obj, **kwargs)

    def save_model(self, request, obj, form, change):
        """Ensure School Admin group is attached and staff flags remain False."""
        obj.is_staff = False
        obj.is_superuser = False
        super().save_model(request, obj, form, change)
        school_admin_group, _ = Group.objects.get_or_create(name='School Admin')
        obj.groups.add(school_admin_group)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Standard User admin for Super Admin oversight of all system accounts.
    """
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)
    readonly_fields = ('id', 'date_joined', 'last_login')

    def has_module_permission(self, request):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)
