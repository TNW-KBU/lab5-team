from django.contrib import admin

from .models import InternshipRequest


@admin.register(InternshipRequest)
class InternshipRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'company_name', 'position', 'status', 'reviewed_by', 'created_at')
    list_filter = ('status', 'student__faculty', 'created_at')
    search_fields = ('student__username', 'student__student_id', 'company_name', 'position')
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at')
