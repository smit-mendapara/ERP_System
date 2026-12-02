"""
Demo accounts configuration and printing logic.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

User = get_user_model()
DEMO_PASSWORD = "Demo@1234"

DEMO_CREDENTIALS_TABLE = [
    {"role": "Django Super Admin", "username": "superadmin", "notes": "for /admin/ access only"},
    {"role": "School Admin", "username": "admin", "notes": "full ERP access"},
    {"role": "Principal", "username": "principal", "notes": "staff user, principal group"},
    {"role": "Accountant", "username": "accountant", "notes": "fee-focused access"},
    {"role": "Librarian", "username": "librarian", "notes": "library-focused access"},
    {"role": "Teacher — Class 8-A", "username": "teacher.8a", "notes": "class teacher of 8-A"},
    {"role": "Teacher — Subject (Maths)", "username": "teacher.maths", "notes": "subject teacher across classes"},
    {"role": "Parent — multi-child", "username": "parent.patel", "notes": "2 children in Classes 5-B and 8-A"},
    {"role": "Parent — overdue fees", "username": "parent.shah", "notes": "1 child with overdue invoice"},
    {"role": "Parent — fully paid", "username": "parent.mehta", "notes": "1 child, all fees paid"},
    {"role": "Parent — sibling discount", "username": "parent.patel2", "notes": "2 children, one with sibling concession"},
    {"role": "Parent — single child Class 12", "username": "parent.singh", "notes": "1 child in Class 12 Science"},
    {"role": "Student — Class 8-A", "username": "student.aarav", "notes": "own report card visible"},
    {"role": "Student — Class 12", "username": "student.priya", "notes": "own report card visible"},
    {"role": "Student — failed term", "username": "student.rohan", "notes": "has a failing subject"},
    {"role": "Student — high performer", "username": "student.ananya", "notes": "top ranker"},
    {"role": "Student — library heavy user", "username": "student.kabir", "notes": "has 3 active loans and a fine"},
    {"role": "Alumni — batch 2025", "username": "alumni.rahul", "notes": "certificate download; school news"}
]

def ensure_core_admin_logins(stdout):
    """Ensures superadmin and admin accounts exist with exact groups and passwords."""
    school_admin_group, _ = Group.objects.get_or_create(name='School Admin')

    # superadmin
    superadmin, _ = User.objects.get_or_create(
        username="superadmin",
        defaults={
            'email': "superadmin@demopublicschool.org",
            'is_staff': True,
            'is_superuser': True,
            'is_active': True
        }
    )
    superadmin.set_password(DEMO_PASSWORD)
    superadmin.is_staff = True
    superadmin.is_superuser = True
    superadmin.save()

    # admin (School Admin)
    admin_user, _ = User.objects.get_or_create(
        username="admin",
        defaults={
            'email': "admin@demopublicschool.org",
            'is_staff': True,
            'is_superuser': False,
            'is_active': True
        }
    )
    admin_user.set_password(DEMO_PASSWORD)
    admin_user.is_staff = True
    admin_user.groups.add(school_admin_group)
    admin_user.save()

def print_credentials_summary(stdout):
    """Prints the formatted credentials table to stdout."""
    stdout.write("\n" + "="*80)
    stdout.write("DEMO DATASET CREDENTIALS (PASSWORD: Demo@1234 FOR ALL)")
    stdout.write("="*80)
    header = f"{'ROLE':<32} | {'USERNAME':<16} | {'NOTES'}"
    stdout.write(header)
    stdout.write("-" * 80)
    for row in DEMO_CREDENTIALS_TABLE:
        stdout.write(f"{row['role']:<32} | {row['username']:<16} | {row['notes']}")
    stdout.write("="*80 + "\n")
