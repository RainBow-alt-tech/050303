from rest_framework import serializers
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    User, InstructorProfile, StudentProfile, 
    CreditRecord, UserLoginLog
)

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    role = serializers.ChoiceField(
        choices=User.Role.choices,
        default=User.Role.STUDENT,
        required=False
    )

    class Meta:
        model = User
        fields = (
            'email', 'password', 'password_confirm', 'role',
            'first_name', 'last_name', 'phone'
        )
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password': '密码不一致'})
        
        if User.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({'email': '该邮箱已被注册'})
        
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            role=validated_data.get('role', User.Role.STUDENT),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            phone=validated_data.get('phone'),
        )
        
        if user.is_student:
            StudentProfile.objects.create(user=user)
        elif user.is_instructor:
            InstructorProfile.objects.create(user=user)
        
        return user


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(request=self.context.get('request'), username=email, password=password)
            if not user:
                raise serializers.ValidationError('邮箱或密码错误')
            if not user.is_active:
                raise serializers.ValidationError('用户已被禁用')
        else:
            raise serializers.ValidationError('请提供邮箱和密码')

        attrs['user'] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    is_vip = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'email', 'phone', 'role', 'role_display',
            'first_name', 'last_name', 'full_name', 'gender',
            'avatar', 'bio', 'birthday', 'location',
            'is_verified', 'is_vip', 'total_credits', 'level',
            'is_student', 'is_instructor', 'is_admin',
            'last_active_at', 'date_joined'
        )
        read_only_fields = (
            'id', 'email', 'role', 'is_verified', 'total_credits',
            'level', 'last_active_at', 'date_joined'
        )

    def get_is_vip(self, obj):
        if hasattr(obj, 'student_profile') and obj.student_profile:
            return obj.student_profile.is_vip
        return False


class UserPublicSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'role', 'role_display', 'first_name', 'last_name',
            'full_name', 'avatar', 'bio'
        )


class InstructorProfileSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)

    class Meta:
        model = InstructorProfile
        fields = (
            'id', 'user', 'title', 'company', 'expertise',
            'teaching_experience', 'total_students', 'total_courses',
            'total_income', 'average_rating', 'introduction',
            'achievements', 'is_featured', 'created_at', 'updated_at'
        )
        read_only_fields = (
            'id', 'user', 'total_students', 'total_courses',
            'total_income', 'average_rating', 'is_featured',
            'created_at', 'updated_at'
        )


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)
    is_vip = serializers.BooleanField(read_only=True)

    class Meta:
        model = StudentProfile
        fields = (
            'id', 'user', 'learning_goals', 'preferred_subjects',
            'total_courses_enrolled', 'total_courses_completed',
            'total_learning_hours', 'total_assignments_submitted',
            'average_score', 'vip_level', 'vip_expire_at', 'is_vip',
            'created_at', 'updated_at'
        )
        read_only_fields = (
            'id', 'user', 'total_courses_enrolled', 'total_courses_completed',
            'total_learning_hours', 'total_assignments_submitted',
            'average_score', 'vip_level', 'vip_expire_at', 'is_vip',
            'created_at', 'updated_at'
        )


class CreditRecordSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = CreditRecord
        fields = (
            'id', 'amount', 'balance', 'type', 'type_display',
            'reason', 'related_order', 'created_at'
        )
        read_only_fields = fields


class UserLoginLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserLoginLog
        fields = (
            'id', 'email', 'ip_address', 'location', 'device',
            'browser', 'is_successful', 'failure_reason', 'created_at'
        )
        read_only_fields = fields


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password': '新密码不一致'})
        return attrs

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('原密码错误')
        return value


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError('该邮箱未注册')
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password': '密码不一致'})
        return attrs


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate(self, attrs):
        refresh = RefreshToken(attrs['refresh'])
        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh)
        }
