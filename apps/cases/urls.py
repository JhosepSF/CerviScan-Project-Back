"""
URLs para Cases API
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CaseViewSet, CaseResultViewSet, CaseReviewViewSet

router = DefaultRouter()
router.register(r'', CaseViewSet, basename='case')
router.register(r'results', CaseResultViewSet, basename='caseresult')
router.register(r'reviews', CaseReviewViewSet, basename='casereview')

urlpatterns = router.urls
