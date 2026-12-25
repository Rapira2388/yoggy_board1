from django.urls import path
from . import views

urlpatterns = [
    path("boards/", views.BoardListView.as_view()),
    path("boards/<slug:slug>/threads/", views.BoardThreadsView.as_view()),
    path("threads/<int:thread_id>/", views.ThreadDetailView.as_view()),
    path("library/", views.BookListCreateView.as_view()),
    path("library/<int:book_id>/", views.BookDetailView.as_view()),
    path("about/", views.AboutView.as_view()),
    path("captcha/", views.CaptchaView.as_view()),
]
