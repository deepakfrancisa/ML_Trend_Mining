from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('datasets', '0002_dataset_arxiv_category_dataset_arxiv_end_year_and_more'),
    ]

    operations = [
        migrations.RenameField(
            model_name='dataset',
            old_name='arxiv_sample_size',
            new_name='arxiv_sample_size_per_year',
        ),
    ]
