from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email field must be set'))
        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        
        if 'role' not in extra_fields:
            extra_fields['role'] = User.Role.STUDENT
        
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = 'student', _('学员')
        INSTRUCTOR = 'instructor', _('讲师')
        ADMIN = 'admin', _('管理员')

    class Gender(models.TextChoices):
        MALE = 'male', _('男')
        FEMALE = 'female', _('女')
        OTHER = 'other', _('其他')
        UNKNOWN = 'unknown', _('未知')

    username = None
    email = models.EmailField(_('邮箱地址'), unique=True, db_index=True)
    phone = models.CharField(_('手机号'), max_length=20, blank=True, null=True, db_index=True)
    role = models.CharField(
        _('角色'),
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True
    )
    gender = models.CharField(
        _('性别'),
        max_length=10,
        choices=Gender.choices,
        default=Gender.UNKNOWN
    )
    avatar = models.ImageField(_('头像'), upload_to='avatars/%Y/%m/', blank=True, null=True)
    bio = models.TextField(_('个人简介'), blank=True, null=True, max_length=500)
    birthday = models.DateField(_('生日'), blank=True, null=True)
    location = models.CharField(_('所在地'), max_length=100, blank=True, null=True)
    
    is_verified = models.BooleanField(_('是否认证'), default=False)
    verified_at = models.DateTimeField(_('认证时间'), blank=True, null=True)
    
    last_active_at = models.DateTimeField(_('最后活跃时间'), default=timezone.now)
    last_login_ip = models.GenericIPAddressField(_('最后登录IP'), blank=True, null=True)
    
    total_credits = models.IntegerField(_('总积分'), default=0)
    level = models.IntegerField(_('等级'), default=1)
    
    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users'
        verbose_name = _('用户')
        verbose_name_plural = _('用户')
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.email} ({self.get_role_display()})'

    def get_full_name(self):
        if self.first_name and self.last_name:
            return f'{self.first_name}{self.last_name}'
        return self.email.split('@')[0]

    def get_short_name(self):
        return self.email.split('@')[0]

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_instructor(self):
        return self.role == self.Role.INSTRUCTOR

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    def update_last_active(self, ip_address=None):
        self.last_active_at = timezone.now()
        if ip_address:
            self.last_login_ip = ip_address
        self.save(update_fields=['last_active_at', 'last_login_ip'])

    def add_credits(self, amount, reason=''):
        self.total_credits += amount
        CreditRecord.objects.create(
            user=self,
            amount=amount,
            balance=self.total_credits,
            reason=reason,
            type=CreditRecord.Type.EARN
        )
        self.save()

    def deduct_credits(self, amount, reason=''):
        if self.total_credits >= amount:
            self.total_credits -= amount
            CreditRecord.objects.create(
                user=self,
                amount=amount,
                balance=self.total_credits,
                reason=reason,
                type=CreditRecord.Type.SPEND
            )
            self.save()
            return True
        return False


class InstructorProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='instructor_profile',
        verbose_name=_('用户')
    )
    title = models.CharField(_('职称'), max_length=100, blank=True, null=True)
    company = models.CharField(_('所在公司'), max_length=200, blank=True, null=True)
    expertise = models.TextField(_('专业领域'), blank=True, null=True)
    teaching_experience = models.IntegerField(_('教学经验(年)'), default=0)
    total_students = models.IntegerField(_('累计学员数'), default=0)
    total_courses = models.IntegerField(_('课程总数'), default=0)
    total_income = models.DecimalField(
        _('累计收入'),
        max_digits=12,
        decimal_places=2,
        default=0.00
    )
    average_rating = models.DecimalField(
        _('平均评分'),
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    introduction = models.TextField(_('讲师介绍'), blank=True, null=True)
    achievements = models.TextField(_('成就'), blank=True, null=True)
    
    is_featured = models.BooleanField(_('是否推荐讲师'), default=False)
    featured_order = models.IntegerField(_('推荐排序'), default=0)
    
    bank_account = models.CharField(_('银行账号'), max_length=50, blank=True, null=True)
    bank_name = models.CharField(_('银行名称'), max_length=100, blank=True, null=True)
    alipay_account = models.CharField(_('支付宝账号'), max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'instructor_profiles'
        verbose_name = _('讲师资料')
        verbose_name_plural = _('讲师资料')
        ordering = ['-is_featured', 'featured_order', '-created_at']

    def __str__(self):
        return f'{self.user.get_full_name()} - {self.title}'


class StudentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile',
        verbose_name=_('用户')
    )
    learning_goals = models.TextField(_('学习目标'), blank=True, null=True)
    preferred_subjects = models.TextField(_('感兴趣的学科'), blank=True, null=True)
    
    total_courses_enrolled = models.IntegerField(_('已报名课程数'), default=0)
    total_courses_completed = models.IntegerField(_('已完成课程数'), default=0)
    total_learning_hours = models.DecimalField(
        _('总学习时长(小时)'),
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    total_assignments_submitted = models.IntegerField(_('提交作业数'), default=0)
    average_score = models.DecimalField(
        _('平均成绩'),
        max_digits=5,
        decimal_places=2,
        default=0.00
    )
    
    vip_level = models.IntegerField(_('VIP等级'), default=0)
    vip_expire_at = models.DateTimeField(_('VIP过期时间'), blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'student_profiles'
        verbose_name = _('学员资料')
        verbose_name_plural = _('学员资料')

    def __str__(self):
        return f'{self.user.get_full_name()} 的学习档案'

    @property
    def is_vip(self):
        if self.vip_expire_at:
            return self.vip_expire_at > timezone.now()
        return False


class CreditRecord(models.Model):
    class Type(models.TextChoices):
        EARN = 'earn', _('获得')
        SPEND = 'spend', _('消耗')

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='credit_records',
        verbose_name=_('用户')
    )
    amount = models.IntegerField(_('积分数量'))
    balance = models.IntegerField(_('当前余额'))
    type = models.CharField(_('类型'), max_length=20, choices=Type.choices)
    reason = models.CharField(_('原因'), max_length=200, blank=True, null=True)
    related_order = models.CharField(_('关联订单'), max_length=50, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'credit_records'
        verbose_name = _('积分记录')
        verbose_name_plural = _('积分记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.email} - {self.get_type_display()} {self.amount} 积分'


class UserLoginLog(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='login_logs',
        verbose_name=_('用户'),
        null=True,
        blank=True
    )
    email = models.EmailField(_('登录邮箱'), blank=True, null=True)
    ip_address = models.GenericIPAddressField(_('IP地址'), blank=True, null=True)
    user_agent = models.TextField(_('User-Agent'), blank=True, null=True)
    location = models.CharField(_('登录地点'), max_length=100, blank=True, null=True)
    device = models.CharField(_('设备'), max_length=50, blank=True, null=True)
    browser = models.CharField(_('浏览器'), max_length=50, blank=True, null=True)
    
    is_successful = models.BooleanField(_('是否成功'), default=True)
    failure_reason = models.CharField(_('失败原因'), max_length=200, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_login_logs'
        verbose_name = _('登录日志')
        verbose_name_plural = _('登录日志')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['email']),
        ]

    def __str__(self):
        return f'{self.email or self.user} - {self.ip_address} - {self.created_at}'
