from django.db import migrations


def seed_boards(apps, schema_editor):
    Board = apps.get_model("board", "Board")
    items = [
        ("view", "Воззрение", "Тексты, понятия и разборы", 1),
        ("practice", "Практика", "Опыт, наблюдение и ритм", 2),
        ("b", "Свободный", "Разговоры без темы", 3),
    ]
    for slug, title, subtitle, order in items:
        Board.objects.update_or_create(
            slug=slug,
            defaults={"title": title, "subtitle": subtitle, "order": order},
        )


def unseed_boards(apps, schema_editor):
    Board = apps.get_model("board", "Board")
    Board.objects.filter(slug__in=["view", "practice", "b"]).delete()


class Migration(migrations.Migration):
    dependencies = [("board", "0001_initial")]
    operations = [migrations.RunPython(seed_boards, unseed_boards)]
