import time
import logging
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

logger = logging.getLogger(__name__)


class ResponseTimeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        response = self.get_response(request)
        duration = time.time() - start_time
        
        response['X-Response-Time'] = f'{duration:.4f}s'
        
        if duration > 1.0:
            logger.warning(
                f'Slow response: {request.method} {request.path} took {duration:.4f}s'
            )
        
        return response


class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.config = getattr(settings, 'RATE_LIMIT_CONFIG', {
            'ENABLED': True,
            'DEFAULT_LIMIT': 100,
            'DEFAULT_WINDOW': 60,
            'CACHE_PREFIX': 'ratelimit:',
        })

    def __call__(self, request):
        if not self.config.get('ENABLED', True):
            return self.get_response(request)
        
        identifier = self._get_identifier(request)
        if not identifier:
            return self.get_response(request)
        
        path = request.path_info
        cache_key = f"{self.config['CACHE_PREFIX']}{identifier}:{path}"
        
        current_count = cache.get(cache_key, 0)
        limit = self.config['DEFAULT_LIMIT']
        window = self.config['DEFAULT_WINDOW']
        
        if current_count >= limit:
            logger.warning(f'Rate limit exceeded for {identifier} on {path}')
            return JsonResponse(
                {
                    'error': 'Rate limit exceeded',
                    'detail': f'Too many requests. Please try again after {window} seconds.',
                    'retry_after': window
                },
                status=429
            )
        
        if current_count == 0:
            cache.set(cache_key, 1, window)
        else:
            cache.incr(cache_key)
        
        return self.get_response(request)

    def _get_identifier(self, request):
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            return f'user:{user.id}'
        
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR', 'unknown')
        
        return f'ip:{ip}'
