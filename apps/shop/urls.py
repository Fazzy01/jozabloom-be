from django.urls import path

from apps.shop.views import (
    AdminCategoryDetailView,
    AdminCategoryListView,
    AdminOrderStatusView,
    AdminOrderListView,
    AdminProductDetailView,
    AdminProductListCreateView,
    CategoryListView,
    MyOrdersView,
    OrderCreateView,
    OrderDetailView,
    PayPalWebhookView,
    ProductDetailView,
    ProductListView,
    VerifyOrderPaymentView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view()),
    path("products/", ProductListView.as_view()),
    path("products/<slug:slug>/", ProductDetailView.as_view()),
    path("orders/", OrderCreateView.as_view()),
    path("orders/mine/", MyOrdersView.as_view()),
    path("orders/verify-payment/", VerifyOrderPaymentView.as_view()),
    path("orders/<str:code>/", OrderDetailView.as_view()),
    path("paypal-webhook/", PayPalWebhookView.as_view()),
    path("admin/products/", AdminProductListCreateView.as_view()),
    path("admin/products/<int:pk>/", AdminProductDetailView.as_view()),
    path("admin/orders/", AdminOrderListView.as_view()),
    path("admin/orders/<int:pk>/", AdminOrderStatusView.as_view()),
    path("admin/categories/", AdminCategoryListView.as_view()),
    path("admin/categories/<int:pk>/", AdminCategoryDetailView.as_view()),
]
