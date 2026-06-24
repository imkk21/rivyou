"""
URL routes for product endpoints.

    GET  /api/products/search                → ProductSearchView
    GET  /api/products/<id>                  → ProductDetailView
    GET  /api/products/category/<category>   → ProductByCategoryView
    POST /api/products/                      → ProductCreateView
"""
from django.urls import path
from .views import (
    ProductSearchView,
    ProductDetailView,
    ProductByCategoryView,
    ProductCreateView,
)

urlpatterns = [
    path('search', ProductSearchView.as_view(), name='product-search'),
    path('category/<str:category>', ProductByCategoryView.as_view(), name='product-by-category'),
    path('<int:pk>', ProductDetailView.as_view(), name='product-detail'),
    path('', ProductCreateView.as_view(), name='product-create'),
]
