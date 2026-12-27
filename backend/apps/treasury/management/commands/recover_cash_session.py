from getpass import getpass

from django.contrib.auth import authenticate
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from apps.treasury.services.exceptions import TreasuryError
from apps.treasury.services.historical_recovery import (
    recover_historical_session,
)


class Command(BaseCommand):

    help = (
        "Recover and close a historical cash session "
        "with explicit management approval and count evidence."
    )

    def add_arguments(self, parser):

        parser.add_argument("--session-id", type=int, required=True)
        parser.add_argument("--username", required=True)
        parser.add_argument("--reason", required=True)

        parser.add_argument(
            "--opening",
            nargs=3,
            action="append",
            default=[],
            metavar=("MAPPING_ID", "AMOUNT", "EVIDENCE"),
        )

        parser.add_argument(
            "--closing",
            nargs=3,
            action="append",
            default=[],
            metavar=("MAPPING_ID", "AMOUNT", "EVIDENCE"),
        )

        parser.add_argument(
            "--discrepancy-reason",
            default="",
        )

        parser.add_argument(
            "--confirm",
            action="store_true",
        )

    def handle(self, *args, **options):

        if not options["confirm"]:
            raise CommandError(
                "Explicit --confirm is required."
            )

        counts = {}

        for count_type in ("opening", "closing"):

            for mapping, amount, evidence in options[count_type]:

                try:
                    mapping_id = int(mapping)
                except ValueError as exc:
                    raise CommandError(
                        "Invalid register account ID."
                    ) from exc

                key = (mapping_id, count_type)

                if mapping_id <= 0 or key in counts:
                    raise CommandError(
                        "Invalid or repeated recovery count."
                    )

                counts[key] = {
                    "amount": amount,
                    "evidence": evidence,
                }

        user = authenticate(
            username=options["username"],
            password=getpass("Manager password: "),
        )

        if (
            user is None
            or not user.is_active
            or user.role not in ("owner", "manager")
        ):
            raise CommandError(
                "Management authentication failed."
            )

        try:

            session = recover_historical_session(
                user=user,
                session_id=options["session_id"],
                reason=options["reason"],
                counts=counts,
                discrepancy_reason=options["discrepancy_reason"],
            )

        except TreasuryError as exc:
            raise CommandError(str(exc)) from exc

        except DatabaseError as exc:
            raise CommandError(
                "Database rejected the recovery. "
                "No recovery transaction was committed."
            ) from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Historical session #{session.pk} recovered successfully."
            )
        )

        self.stdout.write(f"Business date: {session.business_date}")
        self.stdout.write(f"Closed at: {session.closed_at}")
        self.stdout.write(f"Closed by: {user.username}")
        self.stdout.write(f"Discrepancy: {session.has_discrepancy}")
