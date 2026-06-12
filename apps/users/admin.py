# Admin para Users
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

# Por ahora usamos el UserAdmin por defecto de Django
# Descomentar si necesitas customización

# admin.site.unregister(User)
# @admin.register(User)
# class CustomUserAdmin(UserAdmin):
#     list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined']
