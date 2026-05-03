import logging
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from rest_framework import viewsets, status, permissions, throttling
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.parsers import MultiPartParser, FormParser

from .models import InstructorProfile, StudentProfile, CreditRecord, UserLoginLog
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer,
    UserSerializer, UserPublicSerializer,
    InstructorProfileSerializer, StudentProfileSerializer,
    CreditRecordSerializer, UserLoginLogSerializer,
    PasswordChangeSerializer, PasswordResetSerializer,
    PasswordResetConfirmSerializer
)
from core.permissions import IsInstructor, IsAdmin, IsStudent, IsInstructorOrAdmin
from core.responses import success_response, error_response, created_response
from core.pagination import StandardPageNumberPagination

logger = logging.getLogger(__name__)
User = get_user_model()


class LoginThrottle(throttling.AnonRateThrottle):
    rate = '5/min'


class RegisterThrottle(throttling.AnonRateThrottle):
    rate = '10/hour'


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def log_login(user, request, is_successful=True, failure_reason=None):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    
    user_agent = request.META.get('HTTP_USER_AGENT', '')
    
    UserLoginLog.objects.create(
        user=user if is_successful else None,
        email=user.email if user else request.data.get('email'),
        ip_address=ip,
        user_agent=user_agent,
        is_successful=is_successful,
        failure_reason=failure_reason
    )
    
    if user and is_successful:
        user.update_last_active(ip_address=ip)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request):
    serializer = UserLoginSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = serializer.validated_data['user']
        tokens = get_tokens_for_user(user)
        user_data = UserSerializer(user).data
        
        log_login(user, request)
        
        cache.set(f'user:{user.id}:online', True, timeout=settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'].total_seconds())
        
        return success_response({
            'tokens': tokens,
            'user': user_data
        }, message='登录成功')
    
    return error_response(message='登录失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
@throttle_classes([RegisterThrottle])
def register_view(request):
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        tokens = get_tokens_for_user(user)
        user_data = UserSerializer(user).data
        
        return created_response({
            'tokens': tokens,
            'user': user_data
        }, message='注册成功')
    
    return error_response(message='注册失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_view(request):
    try:
        refresh_token = request.data.get('refresh')
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        
        cache.delete(f'user:{request.user.id}:online')
        
        return success_response(message='登出成功')
    except Exception as e:
        return error_response(message='登出失败', data=str(e))


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_current_user_view(request):
    user = request.user
    user_data = UserSerializer(user).data
    
    profile = None
    if user.is_instructor and hasattr(user, 'instructor_profile'):
        profile = InstructorProfileSerializer(user.instructor_profile).data
    elif user.is_student and hasattr(user, 'student_profile'):
        profile = StudentProfileSerializer(user.student_profile).data
    
    user_data['profile'] = profile
    
    return success_response(data=user_data)


@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_current_user_view(request):
    user = request.user
    serializer = UserSerializer(user, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return success_response(data=serializer.data, message='更新成功')
    return error_response(message='更新失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def change_password_view(request):
    serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return success_response(message='密码修改成功')
    return error_response(message='密码修改失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def password_reset_view(request):
    serializer = PasswordResetSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        user = User.objects.filter(email=email).first()
        
        token = f"reset_{user.id}_{int(timezone.now().timestamp())}"
        cache.set(f'password_reset:{token}', user.id, timeout=3600)
        
        logger.info(f"Password reset token for {email}: {token}")
        
        return success_response(message='重置链接已发送到您的邮箱', data={'token': token})
    
    return error_response(message='发送失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def password_reset_confirm_view(request):
    serializer = PasswordResetConfirmSerializer(data=request.data)
    if serializer.is_valid():
        token = serializer.validated_data['token']
        email = serializer.validated_data['email']
        new_password = serializer.validated_data['new_password']
        
        user_id = cache.get(f'password_reset:{token}')
        if not user_id:
            return error_response(message='重置链接已过期')
        
        user = User.objects.filter(id=user_id, email=email).first()
        if not user:
            return error_response(message='无效的重置链接')
        
        user.set_password(new_password)
        user.save()
        cache.delete(f'password_reset:{token}')
        
        return success_response(message='密码重置成功')
    
    return error_response(message='重置失败', data=serializer.errors)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def upload_avatar_view(request):
    user = request.user
    if 'avatar' not in request.FILES:
        return error_response(message='请选择要上传的图片')
    
    avatar = request.FILES['avatar']
    user.avatar = avatar
    user.save()
    
    serializer = UserSerializer(user)
    return success_response(data=serializer.data, message='头像上传成功')


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    pagination_class = StandardPageNumberPagination
    filterset_fields = ['role', 'is_active', 'is_verified']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering_fields = ['date_joined', 'last_active_at', 'total_credits']
    ordering = ['-date_joined']

    @action(detail=True, methods=['POST'], permission_classes=[IsAdmin])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return success_response(message='用户已激活')

    @action(detail=True, methods=['POST'], permission_classes=[IsAdmin])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        if user.is_admin:
            return error_response(message='不能禁用管理员账号')
        user.is_active = False
        user.save()
        return success_response(message='用户已禁用')

    @action(detail=True, methods=['POST'], permission_classes=[IsAdmin])
    def change_role(self, request, pk=None):
        user = self.get_object()
        new_role = request.data.get('role')
        
        if new_role not in [User.Role.STUDENT, User.Role.INSTRUCTOR, User.Role.ADMIN]:
            return error_response(message='无效的角色')
        
        old_role = user.role
        user.role = new_role
        user.save()
        
        if old_role == User.Role.STUDENT and new_role == User.Role.INSTRUCTOR:
            StudentProfile.objects.filter(user=user).delete()
            InstructorProfile.objects.get_or_create(user=user)
        elif old_role == User.Role.INSTRUCTOR and new_role == User.Role.STUDENT:
            InstructorProfile.objects.filter(user=user).delete()
            StudentProfile.objects.get_or_create(user=user)
        
        return success_response(message=f'角色已更新为 {user.get_role_display()}')


class InstructorProfileViewSet(viewsets.ModelViewSet):
    serializer_class = InstructorProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        if self.request.user.is_admin:
            return InstructorProfile.objects.select_related('user').all()
        return InstructorProfile.objects.select_related('user').filter(is_featured=True)

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsInstructorOrAdmin()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['GET', 'PUT', 'PATCH'], permission_classes=[IsInstructor])
    def my_profile(self, request):
        profile, created = InstructorProfile.objects.get_or_create(user=request.user)
        
        if request.method in ['PUT', 'PATCH']:
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return success_response(data=serializer.data)
            return error_response(data=serializer.errors)
        
        serializer = self.get_serializer(profile)
        return success_response(data=serializer.data)


class StudentProfileViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsInstructorOrAdmin]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        return StudentProfile.objects.select_related('user').all()

    @action(detail=False, methods=['GET', 'PUT', 'PATCH'], permission_classes=[IsStudent])
    def my_profile(self, request):
        profile, created = StudentProfile.objects.get_or_create(user=request.user)
        
        if request.method in ['PUT', 'PATCH']:
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return success_response(data=serializer.data)
            return error_response(data=serializer.errors)
        
        serializer = self.get_serializer(profile)
        return success_response(data=serializer.data)


class CreditRecordViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CreditRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardPageNumberPagination
    ordering_fields = ['created_at', 'amount']
    ordering = ['-created_at']

    def get_queryset(self):
        if self.request.user.is_admin:
            return CreditRecord.objects.select_related('user').all()
        return CreditRecord.objects.filter(user=self.request.user)

    @action(detail=False, methods=['GET'])
    def my_credits(self, request):
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return success_response(data=serializer.data)


class UserLoginLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserLoginLogSerializer
    permission_classes = [IsAdmin]
    pagination_class = StandardPageNumberPagination
    filterset_fields = ['is_successful']
    search_fields = ['email', 'ip_address']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        return UserLoginLog.objects.all()

    @action(detail=False, methods=['GET'], permission_classes=[permissions.IsAuthenticated])
    def my_logs(self, request):
        logs = UserLoginLog.objects.filter(user=request.user).order_by('-created_at')[:50]
        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(logs, many=True)
        return success_response(data=serializer.data)
