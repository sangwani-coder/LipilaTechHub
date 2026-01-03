from django.contrib import admin
from .models import Employee, Customer, Application, ContactMessage, JobPosition

# Basic registration
admin.site.register(Customer)
admin.site.register(Application)
admin.site.register(ContactMessage)

# Custom registration for Employee to show more info in the list view
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('get_email', 'role', 'system_role', 'date_added')
    search_fields = ('user__email', 'role')

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Email'


@admin.register(JobPosition)
class JobPositionAdmin(admin.ModelAdmin):
    # Columns shown in the list
    list_display = ('title', 'department', 'job_type', 'is_active', 'created_at', 'closing_at')
    
    # This creates the "toggle" effect in the list view
    list_editable = ('is_active',)
    
    # Sidebar filters
    list_filter = ('is_active', 'department', 'job_type')
    
    # Search box
    search_fields = ('title', 'department')

    def application_count(self, obj):
        return obj.applications.count()
    application_count.short_description = 'Applicants'