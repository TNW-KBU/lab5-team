from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = CustomUser

    list_display = ('username', 'email', 'first_name', 'last_name', 'student_id', 'faculty', 'is_staff')
    list_filter = UserAdmin.list_filter + ('faculty',)
    search_fields = ('username', 'email', 'first_name', 'last_name', 'student_id')

    fieldsets = UserAdmin.fieldsets + (
        ('University Info', {'fields': ('student_id', 'faculty')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('University Info', {'fields': ('email', 'first_name', 'last_name', 'student_id', 'faculty')}),
    )
