import argparse
import hashlib
import os
import re
import sys

from pathlib import Path

import psycopg

from psycopg import IsolationLevel, sql


ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "backend"))

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.production"

from django.conf import settings


def fingerprint_database(configuration, database_name):

    result = {}

    with psycopg.connect(
        dbname=database_name,
        user=configuration["USER"],
        password=configuration["PASSWORD"],
        host=configuration["HOST"],
        port=configuration["PORT"],
    ) as connection:

        connection.read_only = True

        connection.isolation_level = IsolationLevel.REPEATABLE_READ

        with connection.cursor() as cursor:

            cursor.execute("SET LOCAL TIME ZONE 'UTC'")

            cursor.execute(
                """
                SELECT tablename
                FROM pg_catalog.pg_tables
                WHERE schemaname = 'public'
                ORDER BY tablename
                """
            )

            tables = [row[0] for row in cursor.fetchall()]

        for index, table in enumerate(tables):

            digest = hashlib.sha256()

            count = 0

            query = sql.SQL(
                """
                SELECT to_jsonb(t)::text
                FROM {}.{} AS t
                ORDER BY (to_jsonb(t)::text) COLLATE "C"
                """
            ).format(
                sql.Identifier("public"),
                sql.Identifier(table),
            )

            with connection.cursor(name=f"verification_{index}") as cursor:

                cursor.execute(query)

                for row in cursor:

                    encoded = row[0].encode("utf-8")

                    digest.update(
                        len(encoded).to_bytes(8, "big")
                    )

                    digest.update(encoded)

                    count += 1

            result[table] = (
                count,
                digest.hexdigest(),
            )

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("recovery_database")

    args = parser.parse_args()

    configuration = settings.DATABASES["default"]

    original = configuration["NAME"]

    recovery = args.recovery_database

    if not re.fullmatch(
        r"exchangewise_restore_[0-9]{17}",
        recovery,
    ):
        raise SystemExit("Invalid recovery database name.")

    if original == recovery:
        raise SystemExit("Original and recovery databases must differ.")

    if configuration["HOST"] not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ):
        raise SystemExit("Database verification requires a local server.")

    print("Original database:", original)
    print("Recovery database:", recovery)
    print("Verification mode: READ ONLY")

    source = fingerprint_database(configuration, original)

    restored = fingerprint_database(configuration, recovery)

    if not source or not restored:
        raise SystemExit("Database schema is empty.")

    print("Original tables:", len(source))
    print("Recovered tables:", len(restored))

    differences = []

    for table in sorted(set(source) | set(restored)):

        if table not in source or table not in restored:

            differences.append(table)

            print("Missing table:", table)

            continue

        if source[table] != restored[table]:

            differences.append(table)

            print(
                "Difference:",
                table,
                "original rows:",
                source[table][0],
                "recovered rows:",
                restored[table][0],
            )

    print(
        "Original records:",
        sum(value[0] for value in source.values()),
    )

    print(
        "Recovered records:",
        sum(value[0] for value in restored.values()),
    )

    print("Differences found:", len(differences))

    if differences:
        raise SystemExit(
            "Databases differ. Check changes made after the backup."
        )

    print("All public table data fingerprints match.")
    print("Database recovery verification passed successfully.")


if __name__ == "__main__":
    main()
