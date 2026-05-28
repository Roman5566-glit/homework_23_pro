import time
from django.shortcuts import render, redirect
from django.views import View
from django.http import HttpRequest, HttpResponse
from django.core.cache import cache
from django.db.models import Avg, Count
from django.db import connection
from celery.result import AsyncResult
from .models import Author, Book, Review
from .tasks import import_books_from_csv_task


class LoginView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, 'core/login.html')

    def post(self, request: HttpRequest) -> HttpResponse:
        name = request.POST.get('name', 'Гість')
        age = request.POST.get('age', '0')

        response = redirect('welcome-page')
        response.set_cookie('user_name', name, max_age=600, httponly=True)
        request.session['user_age'] = age

        return response


class WelcomeView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        name = request.COOKIES.get('user_name')
        age = request.session.get('user_age')

        if not name or not age:
            return redirect('login-page')

        return render(request, 'core/welcome.html', {'name': name, 'age': age})


class LogoutView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        response = redirect('login-page')
        if 'user_name' in request.COOKIES:
            response.delete_cookie('user_name')
        request.session.flush()
        return response


class BookListView(View):
    """Handles core listing view using optimized query chains and performance benchmarks"""

    def get(self, request: HttpRequest) -> HttpResponse:
        start_unopt = time.perf_counter()
        unoptimized_list = list(Book.objects.all()[:30])
        for book in unoptimized_list:
            _ = book.author.name  
            _ = list(book.reviews.all())
        unoptimized_time = time.perf_counter() - start_unopt

        start_opt = time.perf_counter()
        optimized_list = list(
            Book.objects.select_related('author').prefetch_related('reviews').all()[:30]
        )
        optimized_time = time.perf_counter() - start_opt

        cached_books = cache.get('global_books_dataset')
        if not cached_books:
            cached_books = list(Book.objects.select_related('author').all())
            cache.set('global_books_dataset', cached_books, 300)  

        context = {
            'optimized_books': optimized_list,
            'unoptimized_time': round(unoptimized_time, 5),
            'optimized_time': round(optimized_time, 5),
        }
        return render(request, 'core/book_list.html', context)


def trigger_cache_clear() -> None:
    cache.delete('global_books_dataset')
    cache.delete('anon_books_page_cache')


class StatisticsView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        authors_stat = Author.objects.annotate(
            avg_rating=Avg('books__reviews__rating')
        ).order_by('-avg_rating')

        books_stat = Book.objects.annotate(
            reviews_count=Count('reviews'),
            avg_score=Avg('reviews__rating')
        ).order_by('-reviews_count', '-avg_score')

        return render(request, 'core/stats.html', {
            'authors_stat': authors_stat,
            'books_stat': books_stat
        })


class RawSqlView(View):
    """Executes safe parametrized subqueries demonstrating non-ORM standard lookups"""

    def get(self, request: HttpRequest) -> HttpResponse:
        review_limit = 10
        raw_query = """
            SELECT a.id, a.name FROM core_author a
            JOIN core_book b ON a.id = b.author_id
            JOIN core_review r ON b.id = r.book_id
            GROUP BY a.id, a.name
            HAVING COUNT(r.id) > %s
        """
        authors_with_popular_books = Author.objects.raw(raw_query, [review_limit])

        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM core_book")
            total_books_row = cursor.fetchone()
            total_books_count = total_books_row[0] if total_books_row else 0

        return render(request, 'core/raw_sql.html', {
            'authors': authors_with_popular_books,
            'total_books_count': total_books_count
        })
    

class CeleryImportView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, 'core/celery_import.html')

    def post(self, request: HttpRequest) -> HttpResponse:
        csv_file = request.FILES.get('csv_file')
        email = request.POST.get('email', 'test@example.com')

        if csv_file:
            file_data = csv_file.read().decode('utf-8')
            task = import_books_from_csv_task.delay(file_data, email)
            return redirect('task-status', task_id=task.id)

        return redirect('celery-import')


class CeleryTaskStatusView(View):
    def get(self, request: HttpRequest, task_id: str) -> HttpResponse:
        task_result = AsyncResult(task_id)
        context = {
            'task_id': task_id,
            'status': task_result.status,
            'result': task_result.result if task_result.ready() else 'Обробка триває у фоні...'
        }
        return render(request, 'core/celery_status.html', context)
    