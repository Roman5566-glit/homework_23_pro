from typing import Callable
from django.http import HttpRequest, HttpResponse
from django.core.cache import cache


class CookieAutoRenewalMiddleware:
    """Auto-extends user identity cookies if user interaction remains active"""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)

        if 'user_name' in request.COOKIES:
            response.set_cookie(
                'user_name',
                request.COOKIES['user_name'],
                max_age=600,
                httponly=True
            )
        return response


class AnonymousBookListCacheMiddleware:
    """Caches specific book directory response context strictly for non-authenticated clients"""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path == '/books/' and not request.user.is_authenticated:
            cache_key = 'anon_books_page_cache'
            cached_response = cache.get(cache_key)

            if cached_response:
                return cached_response

            response = self.get_response(request)
            cache.set(cache_key, response, 60)
            return response

        return self.get_response(request)
    