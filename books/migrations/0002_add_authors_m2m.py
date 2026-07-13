from django.db import migrations, models


def forwards_copy_author(apps, schema_editor):
    Book = apps.get_model('books', 'Book')
    Author = apps.get_model('books', 'Author')
    # Copy existing author FK value into the new M2M relation
    for book in Book.objects.all():
        # older migration leaves author_id on the model until we remove it
        author_id = getattr(book, 'author_id', None)
        if author_id:
            try:
                author = Author.objects.get(pk=author_id)
                book.authors.add(author)
            except Author.DoesNotExist:
                continue


class Migration(migrations.Migration):

    dependencies = [
        ('books', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='book',
            name='authors',
            field=models.ManyToManyField(related_name='books', to='books.Author', blank=True),
        ),
        migrations.RunPython(forwards_copy_author, reverse_code=migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='book',
            name='author',
        ),
    ]
