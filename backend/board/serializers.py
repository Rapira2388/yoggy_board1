from rest_framework import serializers
from .models import Board, Book, BookComment, Post, Thread


class BoardSerializer(serializers.ModelSerializer):
    threads_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Board
        fields = ["slug", "title", "subtitle", "order", "threads_count"]


class PostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = [
            "id",
            "thread",
            "body",
            "note",
            "image",
            "thumb",
            "thread_tag",
            "thread_color",
            "is_op",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "thread",
            "thumb",
            "thread_tag",
            "thread_color",
            "is_op",
            "created_at",
        ]


class ThreadListSerializer(serializers.ModelSerializer):
    board_slug = serializers.CharField(source="board.slug", read_only=True)
    posts_count = serializers.IntegerField(read_only=True)
    is_alive = serializers.BooleanField(read_only=True)
    vitality = serializers.FloatField(read_only=True)
    op_post = serializers.SerializerMethodField()

    class Meta:
        model = Thread
        fields = [
            "id",
            "board_slug",
            "title",
            "created_at",
            "bumped_at",
            "expires_at",
            "is_pinned",
            "is_alive",
            "vitality",
            "posts_count",
            "op_post",
        ]

    def get_op_post(self, obj):
        first = obj.posts.first()
        return PostSerializer(first, context=self.context).data if first else None


class ThreadDetailSerializer(serializers.ModelSerializer):
    board_slug = serializers.CharField(source="board.slug", read_only=True)
    is_alive = serializers.BooleanField(read_only=True)
    vitality = serializers.FloatField(read_only=True)
    posts = PostSerializer(many=True, read_only=True)

    class Meta:
        model = Thread
        fields = [
            "id",
            "board_slug",
            "title",
            "created_at",
            "bumped_at",
            "expires_at",
            "is_pinned",
            "is_alive",
            "vitality",
            "posts",
        ]


class BookCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookComment
        fields = ["id", "book", "body", "thread_tag", "thread_color", "created_at"]
        read_only_fields = ["id", "book", "thread_tag", "thread_color", "created_at"]


class BookSerializer(serializers.ModelSerializer):
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "author",
            "annotation",
            "file",
            "cover",
            "created_at",
            "comments_count",
        ]
        read_only_fields = ["id", "created_at", "comments_count"]

    def validate_file(self, value):
        allowed = (".fb2", ".fb2.zip", ".epub", ".pdf")
        name = (value.name or "").lower()
        if not name.endswith(allowed):
            raise serializers.ValidationError(
                "Допустимы форматы: .fb2, .fb2.zip, .epub, .pdf"
            )
        if value.size > 30 * 1024 * 1024:
            raise serializers.ValidationError("Файл больше 30 МБ")
        return value
