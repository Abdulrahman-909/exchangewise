# ExchangeWise Deployment

## Environment

- Windows
- Python 3.12
- PostgreSQL 18
- Django 5.2
- Waitress 3.0.2
- WhiteNoise 6.12.0
- Caddy 2.11.9

## Deployment Architecture

ExchangeWise supports offline single-computer operation
and optional restricted local network access.

- React production frontend served through Django.
- Waitress application server on loopback port 8080.
- Caddy HTTPS reverse proxy on port 8443.
- PostgreSQL restricted to loopback connections.
- Local HTTPS certificates.
- Windows Firewall restrictions for LAN access.

## Starting ExchangeWise

Use the ExchangeWise desktop shortcut.

Alternatively, from the backend directory, run:

    & ..\deployment\start-exchangewise-stack.ps1

Local application address:

    https://127.0.0.1:8443

## Database Backup

From the backend directory, run:

    & ..\deployment\backup-exchangewise.ps1

Backups are stored under:

    %LOCALAPPDATA%\ExchangeWise\Backups

Each backup includes a SHA-256 checksum.

## Recovery Verification

Recovery scripts restore backups into an isolated database
without overwriting the original application database.

The initial recovery verification confirmed:

- 35 source and restored tables.
- 506 source and restored records.
- Zero data fingerprint differences.

## Acceptance Results

- 758 frontend tests passed.
- 13 deployment tests passed.
- Production frontend build passed.
- HTTPS authentication verified.
- HTTP-to-HTTPS redirection verified.
- Offline operation verified.
- Desktop launcher verified.
- Database backup and recovery verified.

## Remaining Acceptance Requirements

- Final backend regression testing.
- Final financial and security audit.
- Separate-device LAN verification.
- Concurrent user acceptance testing.
- External encrypted backup verification.

Production financial operation remains subject to final
acceptance and approval.
