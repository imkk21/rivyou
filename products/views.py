"""
Product views: Search, Detail, Category listing, and Create.
All endpoints are protected (require valid JWT) unless noted otherwise.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import Product
from .serializers import ProductSerializer, ProductCreateSerializer
from .search import search_products


class ProductSearchView(APIView):
    """
    GET /api/products/search?q=<query>&limit=20&category_filter=<cat>

    Search products with three-tier relevance ranking.
    Returns results ranked by: category match > tag match > name/description match.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='q',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description='Search query string.',
            ),
            OpenApiParameter(
                name='limit',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Number of results to return (default: 20).',
            ),
            OpenApiParameter(
                name='category_filter',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Filter results by category (e.g., "Smartphones").',
            ),
        ],
        description="Search products with relevance-ranked results.",
    )
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response(
                {'detail': 'Query parameter "q" is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Parse limit (default 20, max 100)
        try:
            limit = int(request.query_params.get('limit', 20))
            limit = max(1, min(limit, 100))
        except (ValueError, TypeError):
            limit = 20

        category_filter = request.query_params.get('category_filter', None)

        results, total = search_products(
            query=query,
            limit=limit,
            category_filter=category_filter,
        )

        return Response({
            'query': query,
            'total_results': total,
            'returned': len(results),
            'results': results,
        })


class ProductDetailView(APIView):
    """
    GET /api/products/<id>

    Get a single product by its ID.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(description="Retrieve a single product by ID.")
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response(
                {'detail': 'Product not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ProductSerializer(product)
        return Response(serializer.data)


class ProductByCategoryView(APIView):
    """
    GET /api/products/category/<category>

    List all products in a specific category.
    Supports pagination via 'page' and 'page_size' query params.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='page',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Page number (default: 1).',
            ),
            OpenApiParameter(
                name='page_size',
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description='Number of items per page (default: 20, max: 100).',
            ),
        ],
        description="List all products in a category.",
    )
    def get(self, request, category):
        products = Product.objects.filter(category__iexact=category)

        if not products.exists():
            return Response(
                {'detail': f'No products found in category "{category}".'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Simple pagination
        try:
            page = max(1, int(request.query_params.get('page', 1)))
            page_size = max(1, min(int(request.query_params.get('page_size', 20)), 100))
        except (ValueError, TypeError):
            page = 1
            page_size = 20

        total = products.count()
        start = (page - 1) * page_size
        end = start + page_size
        paginated = products[start:end]

        serializer = ProductSerializer(paginated, many=True)
        return Response({
            'category': category,
            'total': total,
            'page': page,
            'page_size': page_size,
            'results': serializer.data,
        })


class ProductCreateView(APIView):
    """
    POST /api/products/

    Create a new product. Admin-only endpoint.
    """
    permission_classes = [IsAdminUser]

    @extend_schema(
        request=ProductCreateSerializer,
        responses={201: ProductSerializer},
        description="Create a new product (admin only).",
    )
    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        if serializer.is_valid():
            product = serializer.save()
            return Response(
                ProductSerializer(product).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
