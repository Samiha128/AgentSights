from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import MyUser


@admin.register(MyUser)
class MyUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Call center", {"fields": ("role", "reporting_to", "company", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Call center", {"fields": ("role", "reporting_to", "company", "phone")}),)
    list_display = ("username", "email", "role", "reporting_to", "is_active")
    list_filter = ("role", "is_active")
