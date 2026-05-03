from rest_framework.response import Response
from rest_framework import status
from collections import OrderedDict


class APIResponse(Response):
    def __init__(self, code=0, message='success', data=None, status_code=None, **kwargs):
        response_data = OrderedDict([
            ('code', code),
            ('message', message),
        ])
        
        if data is not None:
            response_data['data'] = data
        
        for key, value in kwargs.items():
            response_data[key] = value
        
        if status_code is None:
            status_code = status.HTTP_200_OK if code == 0 else status.HTTP_400_BAD_REQUEST
        
        super().__init__(response_data, status=status_code)


def success_response(data=None, message='success', **kwargs):
    return APIResponse(code=0, message=message, data=data, **kwargs)


def error_response(code=400, message='error', data=None, status_code=status.HTTP_400_BAD_REQUEST, **kwargs):
    return APIResponse(code=code, message=message, data=data, status_code=status_code, **kwargs)


def not_found_response(message='Resource not found'):
    return error_response(code=404, message=message, status_code=status.HTTP_404_NOT_FOUND)


def unauthorized_response(message='Unauthorized'):
    return error_response(code=401, message=message, status_code=status.HTTP_401_UNAUTHORIZED)


def forbidden_response(message='Forbidden'):
    return error_response(code=403, message=message, status_code=status.HTTP_403_FORBIDDEN)


def server_error_response(message='Internal server error'):
    return error_response(code=500, message=message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


def created_response(data=None, message='Created successfully'):
    return APIResponse(code=0, message=message, data=data, status_code=status.HTTP_201_CREATED)


def no_content_response(message='No content'):
    return APIResponse(code=0, message=message, status_code=status.HTTP_204_NO_CONTENT)


def paginated_response(paginator, data, message='success'):
    return APIResponse(
        code=0,
        message=message,
        data=OrderedDict([
            ('count', paginator.page.paginator.count),
            ('next', paginator.get_next_link()),
            ('previous', paginator.get_previous_link()),
            ('page', paginator.page.number),
            ('page_size', paginator.page.paginator.per_page),
            ('total_pages', paginator.page.paginator.num_pages),
            ('results', data)
        ])
    )
