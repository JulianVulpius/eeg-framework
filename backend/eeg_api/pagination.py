from rest_framework.pagination import PageNumberPagination


class LogPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500


class OptionalPageNumberPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 1000

    def paginate_queryset(self, queryset, request, view=None):
        params = request.query_params
        if 'page' not in params and self.page_size_query_param not in params:
            return None
        return super().paginate_queryset(queryset, request, view)
