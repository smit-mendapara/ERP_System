from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    AuthorViewSet,
    PublisherViewSet,
    BookCategoryViewSet,
    BookViewSet,
    BookCopyViewSet,
    BookAcquisitionViewSet,
    BorrowingRuleViewSet,
    LibrarySettingsView,
    LibrarianManagementViewSet,
    BorrowerLookupView,
    CirculationViewSet,
    BookLoanViewSet,
    BookReservationViewSet,
    LibraryFineViewSet,
    BookCopyIncidentViewSet,
    StockVerificationViewSet,
    LibraryDashboardView,
    LibraryReportsView,
    BorrowerSelfServiceViewSet,
)

app_name = 'library'

router = DefaultRouter()
router.register('authors', AuthorViewSet, basename='author')
router.register('publishers', PublisherViewSet, basename='publisher')
router.register('categories', BookCategoryViewSet, basename='category')
router.register('books', BookViewSet, basename='book')
router.register('copies', BookCopyViewSet, basename='copy')
router.register('acquisitions', BookAcquisitionViewSet, basename='acquisition')
router.register('rules', BorrowingRuleViewSet, basename='rule')
router.register('librarians', LibrarianManagementViewSet, basename='librarian')
router.register('circulation', CirculationViewSet, basename='circulation')
router.register('loans', BookLoanViewSet, basename='loan')
router.register('reservations', BookReservationViewSet, basename='reservation')
router.register('fines', LibraryFineViewSet, basename='fine')
router.register('incidents', BookCopyIncidentViewSet, basename='incident')
router.register('stock-verification', StockVerificationViewSet, basename='stock-verification')
router.register('self-service', BorrowerSelfServiceViewSet, basename='self-service')

urlpatterns = [
    path('settings/', LibrarySettingsView.as_view(), name='library-settings'),
    path('borrower-lookup/', BorrowerLookupView.as_view(), name='borrower-lookup'),
    path('dashboard/', LibraryDashboardView.as_view(), name='library-dashboard'),
    path('reports/', LibraryReportsView.as_view(), name='library-reports'),
    path('', include(router.urls)),
]
