# GiST index on date range for availability queries (PostgreSQL only)

from django.db import migrations


def create_gist_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("""
            CREATE INDEX IF NOT EXISTS properties_availability_daterange_gist
            ON properties_availability
            USING GIST (daterange(start_date, end_date, '[]'));
        """)


def drop_gist_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("DROP INDEX IF EXISTS properties_availability_daterange_gist;")


class Migration(migrations.Migration):

    dependencies = [
        ("properties", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_gist_index, drop_gist_index),
    ]
