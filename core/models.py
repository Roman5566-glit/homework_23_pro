from django.db import models


class Author(models.Model):
    """Author profile model"""
    name = models.CharField(max_length=150, db_index=True)
    bio = models.TextField(blank=True, null=True)

    def __str__(self) -> str:
        return str(self.name)


class Book(models.Model):
    """Book items attached to specific author"""
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name='books')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    published_year = models.IntegerField(default=2026)

    class Meta:
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['published_year']),
        ]

    def __str__(self) -> str:
        return str(self.title)


class Review(models.Model):
    """Reviews tied to books with strict integer limits"""
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
    text = models.TextField()
    rating = models.IntegerField() 

    class Meta:
        indexes = [
            models.Index(fields=['rating']),  
        ]

    def __str__(self) -> str:
        return f"Review for {self.book.title} - Score: {self.rating}"   
    