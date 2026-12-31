from django.conf import settings
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Board, Book, BookComment, Post, Thread
from .serializers import (
    BoardSerializer,
    BookCommentSerializer,
    BookSerializer,
    PostSerializer,
    ThreadDetailSerializer,
    ThreadListSerializer,
)
from .services import (
    check_captcha,
    format_new_post_notice,
    make_captcha,
    make_thread_identity,
    notify_telegram_group,
    process_upload_image,
)


def get_client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "0.0.0.0")


class BoardListView(APIView):
    def get(self, request):
        boards = Board.objects.annotate(threads_count=Count("threads"))
        return Response(BoardSerializer(boards, many=True).data)


class BoardThreadsView(APIView):
    authentication_classes = []
    permission_classes = []
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, slug: str):
        board = get_object_or_404(Board, slug=slug)
        threads = board.threads.annotate(posts_count=Count("posts")).prefetch_related(
            "posts"
        )
        return Response(
            ThreadListSerializer(threads, many=True, context={"request": request}).data
        )

    def post(self, request, slug: str):
        if not check_captcha(
            request.data.get("captcha_token", ""),
            request.data.get("captcha_answer", ""),
        ):
            return Response(
                {"error": "Неверный ответ на капчу"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        board = get_object_or_404(Board, slug=slug)
        body = (request.data.get("body") or "").strip()
        title = (request.data.get("title") or "").strip()[:140]
        note = (request.data.get("note") or "").strip()[:300]
        if not body:
            return Response(
                {"error": "Текст поста обязателен"}, status=status.HTTP_400_BAD_REQUEST
            )

        thread = Thread.objects.create(board=board, title=title)
        tag, color = make_thread_identity(f"thread:{thread.id}", get_client_ip(request))
        post = Post(
            thread=thread,
            body=body,
            note=note,
            thread_tag=tag,
            thread_color=color,
            is_op=True,
        )
        if "image" in request.FILES:
            full, thumb = process_upload_image(request.FILES["image"])
            post.image.save(f"post_{thread.id}_op.webp", full, save=False)
            post.thumb.save(f"thumb_{thread.id}_op.webp", thumb, save=False)
        post.save()

        notify_telegram_group(
            format_new_post_notice(board.slug, thread.id, post.id, body)
        )
        return Response(
            ThreadDetailSerializer(thread, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CaptchaView(APIView):
    def get(self, request):
        return Response(make_captcha())


class ThreadDetailView(APIView):
    authentication_classes = []
    permission_classes = []
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, thread_id: int):
        thread = get_object_or_404(
            Thread.objects.select_related("board").prefetch_related("posts"),
            pk=thread_id,
        )
        return Response(
            ThreadDetailSerializer(thread, context={"request": request}).data
        )

    def post(self, request, thread_id: int):
        thread = get_object_or_404(Thread.objects.select_related("board"), pk=thread_id)
        if not thread.is_alive:
            return Response(
                {"error": "Тред угас и открыт только для чтения"},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not check_captcha(
            request.data.get("captcha_token", ""),
            request.data.get("captcha_answer", ""),
        ):
            return Response(
                {"error": "Неверный ответ на капчу"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        body = (request.data.get("body") or "").strip()
        note = (request.data.get("note") or "").strip()[:300]
        if not body:
            return Response(
                {"error": "Текст ответа обязателен"}, status=status.HTTP_400_BAD_REQUEST
            )

        tag, color = make_thread_identity(f"thread:{thread.id}", get_client_ip(request))
        post = Post(
            thread=thread,
            body=body,
            note=note,
            thread_tag=tag,
            thread_color=color,
            is_op=False,
        )
        if "image" in request.FILES:
            full, thumb = process_upload_image(request.FILES["image"])
            post.image.save(f"post_{thread.id}.webp", full, save=False)
            post.thumb.save(f"thumb_{thread.id}.webp", thumb, save=False)
        post.save()
        thread.touch()

        notify_telegram_group(
            format_new_post_notice(thread.board.slug, thread.id, post.id, body)
        )
        return Response(
            PostSerializer(post, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class BookListCreateView(APIView):
    authentication_classes = []
    permission_classes = []
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        books = Book.objects.annotate(comments_count=Count("comments"))
        return Response(
            BookSerializer(books, many=True, context={"request": request}).data
        )

    def post(self, request):
        serializer = BookSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        book = serializer.save()
        return Response(
            BookSerializer(book, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class BookDetailView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, book_id: int):
        book = get_object_or_404(
            Book.objects.annotate(comments_count=Count("comments")), pk=book_id
        )
        comments = book.comments.all()
        return Response(
            {
                "book": BookSerializer(book, context={"request": request}).data,
                "comments": BookCommentSerializer(comments, many=True).data,
            }
        )

    def post(self, request, book_id: int):
        book = get_object_or_404(Book, pk=book_id)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response(
                {"error": "Текст комментария обязателен"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tag, color = make_thread_identity(f"book:{book.id}", get_client_ip(request))
        comment = BookComment.objects.create(
            book=book,
            body=body,
            thread_tag=tag,
            thread_color=color,
        )
        return Response(
            BookCommentSerializer(comment).data, status=status.HTTP_201_CREATED
        )


class AboutView(APIView):
    def get(self, request):
        return Response(
            {
                "title": "О нашей группе в Telegram",
                "telegram_url": getattr(settings, "TG_GROUP_URL", ""),
                "description": (
                    "Тихое сообщество вокруг практики и текстов традиции Трики. "
                    "На доске нет аккаунтов и лайков: цветная метка держится только "
                    "внутри одного треда, а ветки живут 72 часа после последнего ответа."
                ),
            }
        )
