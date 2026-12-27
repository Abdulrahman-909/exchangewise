
# ExchangeWise

ExchangeWise is an offline-first, multi-user currency
exchange and remittance accounting system designed
for currency exchange businesses.

## Project Objectives

- Simplify daily currency exchange operations.
- Manage incoming and outgoing remittance records.
- Maintain multi-currency financial accounts.
- Support multiple users over a local network.
- Operate without an internet connection.
- Provide accurate and transparent financial records.

## Planned Features

- Modern dashboard
- Incoming and outgoing remittance records
- Configurable commission rules
- Independent remittance numbering
- Partner account management
- Multi-currency customer accounts
- Currency exchange records
- Daily exchange rates
- Central treasury management
- Customer deposits and loan records
- Income and expense tracking
- Financial reconciliation
- Printable receipts and reports
- User roles and permissions
- Financial audit logs
- Local database backup and recovery
- Dari language and RTL interface

## Technology Stack

### Backend
- Python 3.12
- Django
- Django REST Framework
- PostgreSQL

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- TanStack Query

### Testing
- Pytest
- Vitest
- Playwright

### Deployment
- Windows
- Local Area Network (LAN)
- Waitress

## Project Structure

    exchangewise/
    ├── backend/
    ├── frontend/
    ├── docs/
    ├── scripts/
    ├── deployment/
    ├── tests/
    └── .github/

## Language Support

ExchangeWise supports English and Dari throughout its application interface.

- Dari is the default application language.
- English and Dari can be switched without restarting the application.
- Right-to-left (RTL) and left-to-right (LTR) layouts.
- Persistent language preferences.
- Localized business dates and Kabul timestamps.
- Bilingual financial reports, printing and CSV exports.
- Financial values, currency codes and account identifiers retain their original precision and meaning.

## Development Status

**Milestones M00-M17 implemented.**

**Release status: Release candidate - pending production acceptance.**

ExchangeWise has completed its planned feature development,
offline deployment implementation and scoped final system audit.

### Final Regression Results

| Verification | Result |
|---|---|
| Backend automated tests | 2,183 passed |
| Frontend automated tests | 758 passed |
| Frontend test suites | 46 passed |
| Total automated tests | 2,941 passed |
| Failed automated tests | 0 |
| Production frontend build | Passed |
| ESLint | Passed |
| Django configuration checks | Passed |
| Database migration checks | Passed |
| Python dependency consistency | Passed |

### M16 - Offline Deployment, Backup and Recovery

- Production React and Django integration.
- Windows deployment using Waitress and WhiteNoise.
- Local HTTPS reverse proxy using Caddy.
- Optional restricted LAN access.
- Loopback-only PostgreSQL connections.
- Database backup and isolated recovery tools.
- SHA-256 backup integrity verification.
- One-click Windows desktop launcher.
- Verified offline single-computer operation.
- Successful recovery of 35 tables and 506 records, with zero
  differences in the tested public table data fingerprints.

See [Deployment Guide](deployment/README.md).

### M17 - Final System Audit

- Financial journal integrity and reversal protection.
- Administrative session invalidation and authorization safeguards.
- Read-only inspection of 20 finalized journals.
- 33 financial report reconciliation checks passed.
- 76 account balances reconciled successfully.
- 38 API permission combinations inspected.
- 307 targeted concurrency and integrity regression tests passed.
- Five additional exchange and expense concurrency tests passed.
- Local HTTPS application and browser branding verified.
- Complete backend and frontend regression suites passed.

These results describe the tested implementation and existing
sample data. They do not constitute independent financial or
security certification.

### Known Limitations

- Frontend bundle-size optimization remains deferred.
- Django's HSTS deployment warning remains documented for
  the current IP-address-based deployment.

### Production Acceptance Requirements

- Separate-device LAN connectivity and certificate verification.
- Concurrent user acceptance testing.
- Encrypted external backup and recovery verification.
- Business-owner approval of accounting and operational workflows.
- Final production deployment approval.

The application is ready for controlled acceptance testing.
It is not yet approved for live financial operations.

## License

Proprietary software. All rights reserved.
