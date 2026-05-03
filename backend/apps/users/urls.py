from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    login_view, register_view, logout_view,
    get_current_user_view, update_current_user_view,
    change_password_view, password_reset_view, password_reset_confirm_view,
    upload_avatar_view,
    UserViewSet, InstructorProfileViewSet, StudentProfileViewSet,
    CreditRecordViewSet, UserLoginLogViewSet
)

router = DefaultRouter()
router.register(r'admin/users', UserViewSet, basename='admin-users')
router.register(r'instructors', InstructorProfileViewSet, basename='instructors')
router.register(r'students', StudentProfileViewSet, basename='students')
router.register(r'credits', CreditRecordViewSet, basename='credits')
router.register(r'login-logs', UserLoginLogViewSet, basename='login-logs')

app_name = 'users'

urlpatterns = [
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    path('me/', get_current_user_view, name='current-user'),
    path('me/update/', update_current_user_view, name='update-current-user'),
    path('me/avatar/', upload_avatar_view, name='upload-avatar'),
    
    path('password/change/', change_password_view, name='password-change'),
    path('password/reset/', password_reset_view, name='password-reset'),
    path('password/reset/confirm/', password_reset_confirm_view, name='password-reset-confirm'),
    
    path('', include(router.urls)),
]
