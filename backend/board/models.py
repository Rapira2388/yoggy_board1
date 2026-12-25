from datetime import timedelta
from django.db import models
from django.utils import timezone

THREAD_TTL_HOURS = 72


class Board(models.Model):
    slug = models.SlugField(max_length=32, unique=True)
    title = models.CharField(max_length=80)
    subtitle = models.CharField(max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return f"/{self.slug}/ — {self.title}"


class Thread(models.Model):
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="threads")
    title = models.CharField(max_length=140, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    bumped_at = models.DateTimeField(default=timezone.now, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    is_pinned = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_pinned", "-bumped_at"]

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=THREAD_TTL_HOURS)
        super().save(*args, **kwargs)

    @property
    def is_alive(self) -> bool:
        return self.is_pinned or self.expires_at > timezone.now()

    @property
    def vitality(self) -> float:
        """Остаток жизни треда от 0.0 до 1.0 для линии угасания на фронте."""
        if self.is_pinned:
            return 1.0
        remaining = (self.expires_at - timezone.now()).total_seconds()
        total = timedelta(hours=THREAD_TTL_HOURS).total_seconds()
        return max(0.0, min(1.0, round(remaining / total, 3)))

    def touch(self) -> None:
        now = timezone.now()
        self.bumped_at = now
        self.expires_at = now + timedelta(hours=THREAD_TTL_HOURS)
        self.save(update_fields=["bumped_at", "expires_at"])

    def __str__(self) -> str:
        return self.title or f"Тред #{self.pk}"


class Post(models.Model):
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="posts")
    body = models.TextField(max_length=4000)
    note = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to="posts/%Y/%m/", blank=True, null=True)
    thumb = models.ImageField(upload_to="thumbs/%Y/%m/", blank=True, null=True)
    thread_tag = models.CharField(max_length=16, db_index=True)
    thread_color = models.CharField(max_length=7)
    is_op = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return f"#{self.pk} в треде {self.thread_id}"


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=160, blank=True)
    annotation = models.TextField(max_length=3000, blank=True)
    file = models.FileField(upload_to="library/%Y/%m/")
    cover = models.ImageField(upload_to="covers/%Y/%m/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.author} — {self.title}" if self.author else self.title


class BookComment(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="comments")
    body = models.TextField(max_length=2000)
    thread_tag = models.CharField(max_length=16)
    thread_color = models.CharField(max_length=7)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
