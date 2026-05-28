import csv
import io
from celery import shared_task
from django.core.mail import send_mail
from .models import Book, Author


@shared_task
def import_books_from_csv_task(csv_data_string: str, user_email: str) -> str:
    """Parses text dataset, creates relational nodes, reports execution via background systems"""
    f = io.StringIO(csv_data_string)
    reader = csv.reader(f)

    next(reader, None)

    created_counter = 0
    for row in reader:
        if len(row) < 3:
            continue
        title, author_name, published_year = row[0], row[1], row[2]

        author, _ = Author.objects.get_or_create(name=author_name)

        Book.objects.create(
            title=title,
            author=author,
            published_year=int(published_year)
        )
        created_counter += 1

    send_mail(
        subject='Імпорт даних завершено успішно',
        message=f'Вітаємо! Ваш файл успішно оброблено. Додано нових книг: {created_counter}.',
        from_email='noreply@djangoapp.com',
        recipient_list=[user_email],
        fail_silently=False
    )

    return f"Processed {created_counter} rows successfully."
