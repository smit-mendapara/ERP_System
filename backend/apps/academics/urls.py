from rest_framework.routers import DefaultRouter
from .views import (
    AcademicYearViewSet,
    AcademicTermViewSet,
    ClassGradeViewSet,
    AcademicClassViewSet,
    SectionViewSet,
    SubjectViewSet,
    ClassSubjectViewSet
)

app_name = 'academics'

router = DefaultRouter()
router.register('academic-years', AcademicYearViewSet, basename='academic-year')
router.register('academic-terms', AcademicTermViewSet, basename='academic-term')
router.register('class-grades', ClassGradeViewSet, basename='class-grade')
router.register('academic-classes', AcademicClassViewSet, basename='academic-class')
router.register('sections', SectionViewSet, basename='section')
router.register('subjects', SubjectViewSet, basename='subject')
router.register('class-subjects', ClassSubjectViewSet, basename='class-subject')

urlpatterns = router.urls

