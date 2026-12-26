
# Changelog

All notable changes to ExchangeWise will be documented
in this file.

## [Unreleased]

### M15 - Bilingual English and Dari Localization

#### Added

- Centralized English and Dari translation resources.
- Persistent language selection with Dari as the default.
- Dynamic RTL and LTR application layouts.
- Localized navigation, dashboard and authentication interfaces.
- Bilingual currency exchange and remittance workflows.
- Bilingual treasury registers, sessions, cash movements and cash counts.
- Bilingual partner and customer management, balances and statements.
- Localized income and expense registration, reversals and transaction history.
- Bilingual chart of accounts, journals and general ledger.
- Localized financial reports, reconciliation summaries, printing and CSV exports.
- Bilingual user management and administrative access controls.
- Localized system settings and configuration recovery messages.
- Automated tests for bilingual workflows and language-switching safeguards.

#### Preserved

- Financial and accounting calculations.
- Exact monetary precision and original currency identifiers.
- Existing API contracts and request payloads.
- Authentication, authorization and account protection rules.
- Idempotency and transaction recovery mechanisms.
- Configuration revision and concurrent modification safeguards.

#### Verified

- 2,152 backend tests passed.
- 758 frontend tests passed across 46 test suites.
- 2,910 automated tests passed in total.
- Production frontend build passed.
- ESLint passed.
- Manual bilingual interface verification confirmed by the project developer.

#### Known Limitations

- Frontend bundle-size optimization remains deferred.
- Offline production deployment and recovery procedures require final verification.
- Production financial operations are not yet approved.

## Project Foundation - Historical Notes

### Added

- Initial project repository.
- Project directory structure.
- Git ignore configuration.
- Project documentation.
- Initial technology stack definition.

### Originally Planned

- Backend configuration.
- PostgreSQL database integration.
- Frontend configuration.
- Authentication and authorization.
- Core accounting system.
- Currency exchange and remittance records.
