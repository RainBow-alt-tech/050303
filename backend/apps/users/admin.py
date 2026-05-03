from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User, InstructorProfile, StudentProfile, CreditRecord, UserLoginLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'id', 'email', 'first_name', 'last_name', 'role',
        'is_active', 'is_verified', 'total_credits', 'level',
        'date_joined', 'last_active_at'
    ]
    list_filter = ['role', 'is_active', 'is_verified', 'gender', 'is_staff', 'is_superuser']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-date_joined']
    readonly_fields = ['date_joined', 'last_login', 'last_active_at']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal Info'), {
            'fields': (
                'first_name', 'last_name', 'phone', 'gender',
                'avatar', 'bio', 'birthday', 'location', 'role'
            )
        }),
        (_('Permissions'), {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'groups', 'user_permissions'
            ),
        }),
        (_('Status'), {
            'fields': ('is_verified', 'verified_at')
        }),
        (_('Stats'), {
            'fields': ('total_credits', 'level', 'last_login_ip')
        }),
        (_('Important dates'), {
            'fields': ('last_login', 'last_active_at', 'date_joined')
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'role'),
        }),
    )
    
    actions = ['activate_users', 'deactivate_users', 'make_instructor', 'make_admin']
    
    @admin.action(description='激活选中的用户')
    def activate_users(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f'已激活 {queryset.count()} 个用户')
    
    @admin.action(description='禁用选中的用户')
    def deactivate_users(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'已禁用 {queryset.count()} 个用户')
    
    @admin.action(description='设为讲师')
    def make_instructor(self, request, queryset):
        queryset.update(role=User.Role.INSTRUCTOR)
        for user in queryset:
            InstructorProfile.objects.get_or_create(user=user)
        self.message_user(request, f'已将 {queryset.count()} 个用户设为讲师')
    
    @admin.action(description='设为管理员')
    def make_admin(self, request, queryset):
        queryset.update(role=User.Role.ADMIN, is_staff=True)
        self.message_user(request, f'已将 {queryset.count()} 个用户设为管理员')


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'title', 'company', 'teaching_experience',
        'total_students', 'total_courses', 'total_income',
        'average_rating', 'is_featured', 'featured_order'
    ]
    list_filter = ['is_featured']
    search_fields = [
        'user__email', 'user__first_name', 'user__last_name',
        'title', 'company', 'expertise'
    ]
    list_editable = ['is_featured', 'featured_order']
    ordering = ['-is_featured', 'featured_order']
    readonly_fields = [
        'total_students', 'total_courses', 'total_income',
        'average_rating', 'created_at', 'updated_at'
    ]
    autocomplete_fields = ['user']
    
    fieldsets = (
        (None, {'fields': ('user', 'title', 'company')}),
        (_('专业信息'), {
            'fields': ('expertise', 'teaching_experience', 'introduction', 'achievements')
        }),
        (_('统计数据'), {
            'fields': (
                'total_students', 'total_courses', 'total_income', 'average_rating'
            ),
            'classes': ('collapse',)
        }),
        (_('推荐设置'), {
            'fields': ('is_featured', 'featured_order')
        }),
        (_('财务信息'), {
            'fields': ('bank_account', 'bank_name', 'alipay_account'),
            'classes': ('collapse',)
        }),
        (_('时间'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'total_courses_enrolled', 'total_courses_completed',
        'total_learning_hours', 'average_score', 'vip_level', 'is_vip'
    ]
    list_filter = ['vip_level']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = [
        'total_courses_enrolled', 'total_courses_completed',
        'total_learning_hours', 'total_assignments_submitted',
        'average_score', 'created_at', 'updated_at'
    ]
    autocomplete_fields = ['user']
    
    def is_vip(self, obj):
        return obj.is_vip
    is_vip.boolean = True
    is_vip.short_description = _('是否VIP')


@admin.register(CreditRecord)
class CreditRecordAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'amount', 'balance', 'type', 'reason',
        'related_order', 'created_at'
    ]
    list_filter = ['type']
    search_fields = ['user__email', 'reason', 'related_order']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    autocomplete_fields = ['user']


@admin.register(UserLoginLog)
class UserLoginLogAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'email', 'ip_address', 'location',
        'device', 'browser', 'is_successful', 'failure_reason', 'created_at'
    ]
    list_filter = ['is_successful', 'device', 'browser']
    search_fields = ['email', 'ip_address', 'location', 'user__email']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    autocomplete_fields = ['user']
    list_select_related = ['user']
