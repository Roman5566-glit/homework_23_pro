from django.urls import path
from .views import (
    LoginView, WelcomeView, LogoutView, 
    BookListView, StatisticsView, RawSqlView, 
    CeleryImportView, CeleryTaskStatusView
)


urlpatterns = [
    path('', LoginView.as_view(), name='login-page'),
    path('welcome/', WelcomeView.as_view(), name='welcome-page'),
    path('logout/', LogoutView.as_view(), name='logout-action'),
    path('books/', BookListView.as_view(), name='book-list'),
    path('stats/', StatisticsView.as_view(), name='statistics'),
    path('raw/', RawSqlView.as_view(), name='raw-sql'),
    path('import/', CeleryImportView.as_view(), name='celery-import'),
    path('task/<str:task_id>/', CeleryTaskStatusView.as_view(), name='task-status'),
]
