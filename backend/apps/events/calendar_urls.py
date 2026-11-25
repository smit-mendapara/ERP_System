from django.urls import path
from .views import CalendarView

app_name = 'calendar'

urlpatterns = [
    path('', CalendarView.as_view(), name='calendar-aggregator'),
]
