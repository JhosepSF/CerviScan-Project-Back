"""
URLs para Jobs API
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import InferenceJobViewSet

router = DefaultRouter()
router.register(r'', InferenceJobViewSet, basename='job')

urlpatterns = router.urls
