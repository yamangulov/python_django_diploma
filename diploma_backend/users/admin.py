from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'phone', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    readonly_fields = ('date_joined', 'last_login')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Дополнительная информация', {'fields': ('phone', 'avatar')}),
    )
    filter_horizontal = ('groups', 'user_permissions',)
    
    def delete_model(self, request, obj):
        """Мягкое удаление - деактивация вместо удаления"""
        obj.is_active = False
        obj.save()
    
    def delete_queryset(self, request, queryset):
        """Мягкое удаление для массовых операций"""
        queryset.update(is_active=False)
