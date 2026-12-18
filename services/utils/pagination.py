from rest_framework import status
from rest_framework.pagination import PageNumberPagination

DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20


class CustomPaginator(PageNumberPagination):
    page = DEFAULT_PAGE
    page_size = DEFAULT_PAGE_SIZE
    page_size_query_param = "limit"

    def generate_response(self, query_set, serializer_obj, request):
        if request.GET.get("is_paging") == "false":
            page_data = query_set
            serialized_page = serializer_obj(
                page_data, many=True, context={"request": request}
            )
            response = {
                "total": query_set.count(),
                "total_pages": 1,
                "page": int(request.GET.get("page", DEFAULT_PAGE)),
                "limit": query_set.count(),
                "results": serialized_page.data,
            }
        else:
            try:
                page_data = self.paginate_queryset(query_set, request)
            except Exception:
                return {
                    "status": status.HTTP_400_BAD_REQUEST,
                    "message": "No results found for the requested page",
                }
            serialized_page = serializer_obj(
                page_data, many=True, context={"request": request}
            )
            response = {
                "total": self.page.paginator.count,
                "total_pages": self.page.paginator.num_pages,
                "page": int(request.GET.get("page", DEFAULT_PAGE)),
                "limit": int(request.GET.get("limit", self.page_size)),
                "results": serialized_page.data,
            }
        return response
