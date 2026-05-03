from rest_framework.permissions import BasePermission, IsAuthenticated, AllowAny


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'


class IsInstructor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'instructor'


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsInstructorOrAdmin(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.user.role in ['instructor', 'admin']


class IsOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_authenticated and request.user.role == 'admin':
            return True
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        if hasattr(obj, 'student'):
            return obj.student == request.user
        return False


class IsCourseInstructorOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_authenticated and request.user.role == 'admin':
            return True
        if hasattr(obj, 'course'):
            course = obj.course
            return course.instructor == request.user
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        return False


class IsPaidStudentOrInstructorOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False
        
        if request.user.role in ['instructor', 'admin']:
            return True
        
        if hasattr(obj, 'course'):
            course = obj.course
            if course.instructor == request.user:
                return True
            return self._has_purchased(request.user, course)
        
        if hasattr(obj, 'instructor'):
            if obj.instructor == request.user:
                return True
            return self._has_purchased(request.user, obj)
        
        return self._has_purchased(request.user, obj)

    def _has_purchased(self, user, course):
        from apps.orders.models import Order
        return Order.objects.filter(
            user=user,
            course=course,
            status='paid'
        ).exists()


class CanViewCourse(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return obj.is_free or obj.preview_enabled
        
        if request.user.role in ['instructor', 'admin']:
            return True
        
        if obj.instructor == request.user:
            return True
        
        from apps.orders.models import Order
        has_purchased = Order.objects.filter(
            user=request.user,
            course=obj,
            status='paid'
        ).exists()
        
        if has_purchased:
            return True
        
        return obj.is_free or obj.preview_enabled
