from django.contrib import admin
from .models import Employee, Customer, Application, ContactMessage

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