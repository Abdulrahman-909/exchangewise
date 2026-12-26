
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

Currently under development.

**Completed milestone: M15 - Bilingual English and Dari Localization**

### Verification

| Verification | Result |
|---|---|
| Backend regression tests | 2,152 passed |
| Frontend regression tests | 758 passed |
| Frontend test suites | 46 passed |
| Production frontend build | Passed |
| ESLint | Passed |
| Manual bilingual interface verification | Passed |

Total automated tests passed: **2,910**.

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

| M16 Acceptance Check | Result |
| --- | --- |
| Frontend automated tests | 758 passed |
| Deployment automated tests | 13 passed |
| HTTPS authentication | Passed |
| HTTP-to-HTTPS redirect | Passed |
| Desktop launcher | Passed |
| Offline operation | Passed |
| Database backup and recovery | Passed |
| Restored tables | 35 |
| Restored records | 506 |
| Database fingerprint differences | 0 |
| Separate-device LAN testing | Pending |
| Concurrent user acceptance | Pending |
| External encrypted backup | Pending |
| Final financial and security audit | Pending |

See [Deployment Guide](deployment/README.md).

### Remaining Milestones

- M17 - Final system audit and production release.

Not yet approved for production financial operations.

## License

Proprietary software. All rights reserved.
