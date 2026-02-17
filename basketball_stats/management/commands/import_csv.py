import csv
import os
from django.core.management.base import BaseCommand
from django.db import models as django_models
from basketball_stats.models import Team, TeamStat, Player


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = os.path.join(BASE_DIR, "data")

TEAMS_CSV = os.path.join(DATA_DIR, "competition_teams.csv")
TEAM_STATS_CSV = os.path.join(DATA_DIR, "team_advanced_stats.csv")
PLAYERS_CSV = os.path.join(DATA_DIR, "player_advanced_2526.csv")

BATCH_SIZE = 1000


def coerce_value(field, value):
    """Convert a CSV string value to the appropriate Python type for a model field."""
    if value == "" or value is None:
        if isinstance(field, (django_models.CharField,)):
            return field.default if field.has_default() else ""
        return None

    if isinstance(field, django_models.BooleanField):
        return value.upper() in ("TRUE", "1", "YES")
    if isinstance(field, django_models.IntegerField):
        return int(float(value))
    if isinstance(field, django_models.FloatField):
        return float(value)
    return value


def import_model(model, csv_path, stdout):
    """Import a CSV file into a Django model using bulk_create."""
    field_map = {f.name: f for f in model._meta.get_fields() if hasattr(f, "column")}

    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            batch = []
            total = 0

            for row in reader:
                kwargs = {}
                for col, value in row.items():
                    if col in field_map:
                        kwargs[col] = coerce_value(field_map[col], value)

                batch.append(model(**kwargs))

                if len(batch) >= BATCH_SIZE:
                    model.objects.bulk_create(batch, ignore_conflicts=True)
                    total += len(batch)
                    batch = []

            if batch:
                model.objects.bulk_create(batch, ignore_conflicts=True)
                total += len(batch)

            stdout.write(f"  Imported {total} rows into {model.__name__}")
    except FileNotFoundError:
        stdout.write(f"  Skipping {model.__name__}: {csv_path} not found")


class Command(BaseCommand):
    help = "Import basketball stats from CSV files"

    def handle(self, *args, **options):
        self.stdout.write("Importing teams...")
        import_model(Team, TEAMS_CSV, self.stdout)

        self.stdout.write("Importing team stats...")
        import_model(TeamStat, TEAM_STATS_CSV, self.stdout)

        self.stdout.write("Importing players...")
        import_model(Player, PLAYERS_CSV, self.stdout)

        self.stdout.write(self.style.SUCCESS("Done!"))
