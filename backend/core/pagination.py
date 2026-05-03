from rest_framework.pagination import PageNumberPagination, LimitOffsetPagination, CursorPagination
from rest_framework.response import Response
from collections import OrderedDict


class StandardPageNumberPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('code', 0),
            ('message', 'success'),
            ('data', OrderedDict([
                ('count', self.page.paginator.count),
                ('next', self.get_next_link()),
                ('previous', self.get_previous_link()),
                ('page', self.page.number),
                ('page_size', self.page.paginator.per_page),
                ('total_pages', self.page.paginator.num_pages),
                ('results', data)
            ]))
        ]))


class LargeResultsSetPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 500


class SmallResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50


class CustomLimitOffsetPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100
    limit_query_param = 'limit'
    offset_query_param = 'offset'

    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('code', 0),
            ('message', 'success'),
            ('data', OrderedDict([
                ('count', self.count),
                ('next', self.get_next_link()),
                ('previous', self.get_previous_link()),
                ('offset', self.get_offset(self.request)),
                ('limit', self.get_limit(self.request)),
                ('results', data)
            ]))
        ]))


class CursorPaginationWithOrdering(CursorPagination):
    ordering = '-created_at'
    page_size = 20
    cursor_query_param = 'cursor'
    page_size_query_param = 'page_size'
    max_page_size = 100
