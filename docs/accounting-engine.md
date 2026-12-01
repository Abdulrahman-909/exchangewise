# ExchangeWise Accounting Engine

## 1. Overview

Milestone: M03 - Accounting Engine

The accounting engine provides the financial
foundation for ExchangeWise using double-entry
bookkeeping and currency-specific ledger accounts.

The engine is designed for an offline-first,
multi-user LAN environment.

## 2. Core Models

- Account
- JournalEntry
- JournalEntryLine
- JournalSequence

## 3. Account Types

| Account Type | Normal Balance |
|--------------|----------------|
| Asset        | Debit          |
| Liability    | Credit         |
| Equity       | Credit         |
| Revenue      | Credit         |
| Expense      | Debit          |

## 4. Chart of Accounts

The initial seeded chart contains:

- 75 total accounts
- 56 postable accounts
- 19 non-postable accounts

Root account groups:

- 1000 - Assets
- 2000 - Liabilities
- 3000 - Equity
- 4000 - Revenue
- 5000 - Expenses

These counts describe the initial seed configuration.

## 5. Supported Currencies

- AFN
- USD
- PKR
- EUR

Each postable account belongs to a specific currency.

Journal entries must balance independently
for every currency involved.

## 6. Journal Entry Lifecycle

Supported statuses:

- Draft
- Posted
- Reversed

Lifecycle:

Draft -> Posted -> Reversed

Posted financial content cannot be directly
edited or deleted through the accounting API.

Corrections are performed through reversal entries.

## 7. Posting Rules

- At least two journal lines are required.
- Every line must reference a valid account.
- Posting requires active, postable accounts.
- Each line must contain exactly one positive side.
- Negative amounts are prohibited.
- Non-finite amounts are prohibited.
- Currency precision must be respected.
- Debit and credit totals must balance per currency.
- Future posting dates are prohibited.
- Posting operations use atomic transactions.

## 8. Journal Numbering

Journal numbers follow this format:

JE-YYYY-NNNNNN

Example:

JE-2026-000001

Sequences are managed independently by year.

Database locking protects concurrent allocation.

## 9. Idempotency

Non-empty source references are unique
within their source type.

Matching retries can return an existing entry
without creating duplicate journal lines.

Conflicting requests are rejected.

Known retry edge cases remain under review.

## 10. Reversal Engine

A reversal creates a separate journal entry
with debit and credit amounts exchanged.

The original financial content is preserved.

The original entry becomes reversed.

Reversal operations are atomic.

Duplicate reversals are prohibited.

## 11. Balance Calculation

Debit-normal accounts:

Balance = Total Debit - Total Credit

Credit-normal accounts:

Balance = Total Credit - Total Debit

Posted and reversed original entries are included.

Draft entries are excluded.

Historical balances use the journal entry date.

Inactive accounts can retain financial balances.

Formal reports must account for inactive accounts
with relevant financial activity.

## 12. Financial Precision

Journal amounts:

- Maximum digits: 24
- Decimal places: 6

Balance serialization:

- Maximum digits: 50
- Decimal places: 6

Python Decimal and PostgreSQL numeric arithmetic
are used for financial calculations.

Financial API amounts are represented as strings.

## 13. API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/accounting/accounts/ |
| GET | /api/accounting/accounts/{id}/ |
| GET | /api/accounting/accounts/{id}/balance/ |
| GET | /api/accounting/balances/ |
| GET | /api/accounting/journals/ |
| POST | /api/accounting/journals/ |
| GET | /api/accounting/journals/{id}/ |
| POST | /api/accounting/journals/{id}/reverse/ |

## 14. Role Permissions

| Role | Accounting API Access |
|------|-----------------------|
| Owner | Allowed |
| Manager | Allowed |
| Accountant | Allowed |
| Cashier | Denied |
| Viewer | Denied |
| Anonymous | Denied |

Inactive users are denied access.

The public journal creation API accepts
manual and opening journal source types.

## 15. Database Protection

Database protection includes:

- Check constraints
- Unique constraints
- Protected foreign keys
- Atomic transactions
- Row-level locking
- Journal immutability triggers
- Journal line protection triggers
- Posting validation triggers
- Reversal consistency triggers
- Account structure protection
- Currency structure protection

Verified development database configuration:

- Isolation level: READ COMMITTED
- Autocommit: True
- Atomic requests: False

## 16. Authentication and Security

- Django session authentication
- CSRF protection
- Role-based authorization
- HttpOnly session cookies
- SameSite cookie protection
- Secure cookies in production

Production LAN HTTPS configuration
must be completed before deployment.

## 17. Test Baseline

Last recorded successful test baseline:

- Accounting tests: 496
- Total backend tests: 634
- Frontend tests: 135
- Combined backend and frontend tests: 769

Accounting tests are included in the backend total.

Backend test command:

python backend/manage.py test apps.accounts apps.currencies apps.accounting --keepdb -v 2

Frontend test command from the frontend directory:

npm run test -- --run

## 18. Known Limitations

- Idempotency retry edge cases require improvement.
- Concurrent locking and deadlock handling require review.
- Multi-query balance snapshot consistency requires review.
- Some service-level input validation requires improvement.
- Financial period closing is not implemented.
- Functional currency valuation is not implemented.
- Parent account balance aggregation is not implemented.
- Production database privileges require hardening.
- Production HTTPS configuration is pending.
- Formal financial reporting is pending.

## 19. Future Integration

The accounting engine will support:

- M04 - Treasury Management
- M05 - Currency Exchange
- M06 - Partner Management
- M07 - Remittance Management
- M08 - Customer Accounts
- M09 - Expense Management
- M10 - Journal Management
- M11 - Reports and Printing
- M12 - Audit, Security and Backups
- M13 - Integration and Deployment

## 20. Development Status

M03 accounting engine implementation, code review,
essential corrections and regression testing are complete.

### Final Verification

- Accounting tests: 550 passed.
- Backend tests: 688 passed.
- Frontend tests: 135 passed.
- Total tests: 823 passed.
- ESLint: passed.
- TypeScript compilation: passed.
- Production build: passed.
- Accounting migrations: 12 applied.

### Database Verification

- Total accounts: 75.
- Postable accounts: 56.
- Non-postable accounts: 19.
- Journal entries: 0.
- Journal lines: 0.
- Journal sequences: 0.

## 21. Post-Review Improvements

### Idempotency

- Identical retries remain valid after account or currency deactivation.
- Retries without an explicit date remain valid across date changes.
- Concurrent duplicate source references are tested.
- Duplicate requests do not create additional journal entries.

### Service Validation

- Journal descriptions are limited to 1000 characters.
- Unnecessary reversal line locks have been removed.
- Existing financial validation rules remain enforced.

### Database Concurrency

Migration 0012 replaces exclusive posting validation locks
with shared locks for accounts and currencies.

A concurrent regression test confirms that two independent
journal entries using shared accounts can post successfully.

This does not guarantee the absence of all possible deadlocks.

### API Improvements

- Strict financial amount validation.
- Strict integer and string input validation.
- Journal date range validation.
- Stable ordering for paginated results.
- Safe database error responses.
- Retryable database conflicts return HTTP 503.

### Balance Service Improvements

- Single-query account balance calculation.
- Single-query grouped balance calculation.
- Consistent statement-level balance snapshots.
- Improved currency and boolean input validation.
- Large decimal aggregation regression tests.
- Removal of redundant account existence queries.

## 22. Remaining Technical Work

Deferred improvements must be tracked in:

docs/technical-backlog.md

Each future milestone must review its assigned backlog items
before milestone completion.

Known limitations include account hierarchy concurrency,
database runtime privileges, historical reporting policies,
large-scale performance, LAN security and deployment testing.

The frontend production build succeeds but currently reports
a JavaScript chunk size warning.

## 23. Production Readiness

M03 has passed the documented regression tests.

This document does not certify production readiness.

The accounting engine remains a development-stage component.

Real financial use requires independent accounting,
security, operational and applicable regulatory validation.
