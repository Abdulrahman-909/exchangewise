# ExchangeWise Technical Backlog

## 1. Purpose

This document tracks deferred technical improvements,
known limitations, security requirements and integration risks.

Every milestone must review its assigned backlog items
before completion.

Passing automated tests does not certify production readiness.

## 2. Priority Levels

- P0: Production blocker.
- P1: High priority.
- P2: Medium priority.
- P3: Low priority.

## 3. Backlog Items

### TL-01 - Account Hierarchy Concurrency

Priority: P1
Milestone: M10 or before account management is enabled
Status: Open

Problem:
Concurrent account hierarchy changes may cause lock conflicts
or deadlocks.

Required work:
- Review parent and child account locking.
- Establish consistent lock ordering.
- Protect against concurrent circular relationships.
- Review direct database operations.

Acceptance criteria:
- Concurrent hierarchy regression tests pass.
- Invalid relationships are rejected.
- Failed operations leave account structures unchanged.

### TL-02 - Database Runtime Permissions

Priority: P0
Milestone: M12
Status: Open

Problem:
The application database role currently owns database objects.
Database ownership can weaken trigger-based protection.

Required work:
- Separate migration and runtime database roles.
- Apply least-privilege permissions.
- Restrict destructive database operations.
- Prevent runtime modification of protection triggers.

Acceptance criteria:
- Normal application operations succeed.
- Unauthorized DDL and TRUNCATE operations are rejected.
- Database protection tests pass with runtime permissions.

### TL-03 - Balance List Pagination

Priority: P2
Milestone: M11
Status: Open

Problem:
The balance list endpoint returns an unpaginated result.

Required work:
- Review reporting and pagination requirements.
- Introduce bounded responses where appropriate.
- Preserve complete reporting and export capabilities.

Acceptance criteria:
- Large account lists remain manageable.
- Pagination does not duplicate or omit static results.
- Balance calculations remain accurate.

### TL-04 - Aggregate Decimal Limits

Priority: P2
Milestone: M11
Status: Open

Problem:
Aggregate calculations and API serialization have finite
decimal precision limits.

Required work:
- Review maximum supported financial totals.
- Document numerical limits.
- Test values near serialization boundaries.
- Define safe overflow handling.

Acceptance criteria:
- Supported financial totals remain exact.
- Unsupported totals fail safely.
- No silent rounding or truncation occurs.

### TL-05 - Inactive Account Reporting

Priority: P1
Milestone: M11
Status: Open

Problem:
Inactive accounts are excluded from balance lists by default.

Required work:
- Define inactive account reporting policies.
- Include relevant historical financial balances.
- Prevent incomplete financial reports.

Acceptance criteria:
- Deactivation does not hide financial obligations.
- Historical and current reports reconcile correctly.

### TL-06 - Historical Account Visibility

Priority: P1
Milestone: M11
Status: Open

Problem:
Historical balance queries use current account metadata
and current account visibility rules.

Required work:
- Define historical reporting requirements.
- Review account activation history.
- Introduce historical metadata where required.

Acceptance criteria:
- Historical reports follow documented visibility rules.
- Account deactivation does not distort historical totals.

### TL-07 - Session Expiration and Polling

Priority: P1
Milestone: M12
Status: Open

Problem:
Background frontend polling may extend authenticated sessions.

Required work:
- Distinguish user activity from background requests.
- Define idle and absolute session expiration.
- Review automatic screen locking.

Acceptance criteria:
- Background polling cannot indefinitely extend idle sessions.
- Expired sessions require authentication.

### TL-08 - LAN HTTPS

Priority: P0
Milestone: M12-M13
Status: Open

Problem:
Local network traffic requires transport protection.

Required work:
- Configure HTTPS for LAN deployment.
- Review certificate trust.
- Protect authentication cookies and CSRF tokens.
- Document offline certificate management.

Acceptance criteria:
- Authorized LAN clients use trusted HTTPS.
- Authentication traffic is encrypted.
- Internet access is not required for normal operation.

### TL-09 - Production Configuration

Priority: P0
Milestone: M13
Status: Open

Required work:
- Configure production host restrictions.
- Disable debug mode.
- Secure environment variables.
- Configure HTTPS enforcement.
- Review production server configuration.

Acceptance criteria:
- Django deployment checks are reviewed.
- Sensitive configuration is not exposed.
- Unauthorized hosts are rejected.

### TL-10 - Large Database Performance

Priority: P1
Milestone: M13
Status: Open

Required work:
- Generate representative synthetic financial datasets.
- Benchmark journal and balance queries.
- Review PostgreSQL query execution plans.
- Optimize indexes where justified.

Acceptance criteria:
- Performance targets are documented and measured.
- Large datasets do not compromise financial accuracy.

### TL-11 - Multi-user Stress Testing

Priority: P1
Milestone: M13
Status: Open

Required work:
- Test simultaneous LAN users.
- Test shared-account posting.
- Test duplicate submissions.
- Test database lock contention.
- Test interrupted requests and recovery.

Acceptance criteria:
- No duplicate financial transactions.
- No lost committed transactions.
- Temporary database conflicts are handled safely.
- Financial balances reconcile after stress testing.

### TL-12 - Source Reference Policy

Priority: P1
Milestone: M04-M09
Status: Open

Problem:
The internal posting service permits blank source references.

Required work:
- Require stable unique references for business operations.
- Define reference formats for each business module.
- Preserve references across request retries.
- Integrate business operations with atomic journal posting.

Acceptance criteria:
- Repeated business requests cannot post twice.
- Conflicting requests are rejected.
- Failed transactions roll back completely.

### TL-13 - Journal Response Consistency

Priority: P2
Milestone: M10
Status: Open

Problem:
A journal may be reversed between transaction completion
and API response serialization.

Required work:
- Define expected response consistency.
- Review post-commit journal retrieval.
- Test concurrent posting and reversal responses.

Acceptance criteria:
- Responses accurately represent documented transaction state.
- Clients handle concurrent status changes correctly.

### TL-14 - Opening Balance Permissions

Priority: P1
Milestone: M10
Status: Open

Required work:
- Define authorized opening balance roles.
- Review approval requirements.
- Prevent unauthorized opening balance registration.
- Record appropriate audit information.

Acceptance criteria:
- Approved permission matrix is enforced.
- Unauthorized operations are rejected.
- Permission regression tests pass.

### TL-15 - Journal Timestamp Immutability

Priority: P2
Milestone: M12
Status: Open

Problem:
The updated_at field has different protection rules
from immutable financial journal fields.

Required work:
- Define timestamp modification policy.
- Review database trigger protection.
- Integrate timestamp changes with audit logging.

Acceptance criteria:
- Unauthorized timestamp modifications are rejected
  according to the approved policy.
- Legitimate reversals remain functional.

### TL-16 - Frontend Bundle Optimization

Priority: P3
Milestone: M13
Status: Open

Current measurement:
- JavaScript bundle: 586.03 kB.
- Gzip size: 182.18 kB.
- Vite warning threshold: 500 kB.

Required work:
- Introduce route-based lazy loading.
- Review dynamic imports.
- Evaluate dependency and chunk sizes.
- Preserve offline functionality.

Acceptance criteria:
- Bundle optimization is measured.
- Frontend tests and production build pass.
- Offline functionality remains available.

## 4. Future Business Module Concurrency

These are planned integration requirements,
not confirmed defects in the current accounting engine.

### M04 - Treasury

- Concurrent cash withdrawals.
- Insufficient balance prevention.
- Atomic cash and journal updates.
- Cash reconciliation.

### M05 - Currency Exchange

- Concurrent currency exchange operations.
- Consistent exchange rate selection.
- Atomic multi-currency posting.
- Approved profit and loss calculation policy.

### M06 - Partners

- Concurrent partner balance updates.
- Settlement consistency.
- Duplicate settlement prevention.

### M07 - Remittance

- Duplicate remittance payment prevention.
- Concurrent remittance numbering.
- Commission calculation consistency.
- Atomic remittance and journal posting.

### M08 - Customer Accounts

- Concurrent deposits and withdrawals.
- Insufficient customer balance prevention.
- Duplicate transaction prevention.

### M09 - Expenses

- Concurrent expense registration.
- Cash balance protection.
- Atomic expense and journal posting.

### M10 - Journal Management

- Account hierarchy concurrency.
- Opening balance permissions.
- Journal response consistency.
- Concurrent reversal handling.

### M11 - Reports and Printing

- Historical reporting consistency.
- Inactive account reporting.
- Decimal aggregation boundaries.
- Financial reconciliation.
- Currency valuation policies.

### M12 - Audit, Security and Backups

- Database least-privilege permissions.
- Audit trail protection.
- Session security.
- Backup and restoration testing.
- Transport security.

### M13 - Integration and Deployment

- End-to-end integration testing.
- Multi-user LAN stress testing.
- Large database performance.
- Offline operation testing.
- Production configuration.
- Frontend optimization.

## 5. Backlog Completion Policy

An item may be closed only when:

- Its requirements are reviewed.
- The implementation is completed or an alternative is approved.
- Relevant automated tests pass.
- Regression testing passes.
- Documentation is updated.
- Remaining risks are recorded.

Production blockers must not be silently deferred.

## 6. Current Baseline

Recorded after M03 regression testing:

- Accounting tests: 550 passed.
- Backend tests: 688 passed.
- Frontend tests: 135 passed.
- Total tests: 823 passed.
- ESLint: passed.
- Production build: passed.
- Accounting migrations: 12 applied.
- Open technical backlog items: 16.

## 7. Production Readiness

ExchangeWise remains a development-stage system.

Independent accounting, security, operational and applicable
regulatory validation is required before real financial use.

## M04 - Treasury follow-up backlog

Status: Implemented; browser acceptance testing incomplete.

- Fix empty currency account selector in cash count form.
- Complete browser testing of cash deposits, withdrawals and transfers.
- Verify opening counts, closing counts and session closure.
- Implement safe recovery for uncertain transaction outcomes.
- Review localStorage recovery limitations and cross-tab concurrency.
- Implement controlled historical session recovery.
- Review treasury correction and reversal workflows.
- Verify dedicated ledger account provisioning for multiple registers.
- Review balance consistency and concurrent operations.
- Complete Dari and English translations.
- Support dynamic RTL and LTR layouts.
- Improve treasury UI and responsive design.
- Complete multi-user LAN acceptance testing.

Validation completed before the final session filter patch:
- Backend: 1416 tests passed.
- Frontend: 165 tests passed.

Production readiness: Not approved.
Financial integrity, security and acceptance testing remain required.

## M05 - Currency Exchange Follow-up

- Implement exchange gain/loss valuation and reporting.
- Improve pending transaction recovery and cross-tab coordination.
- Reject direct FX clearing account usage in public treasury APIs.
- Add exchange recovery and concurrency regression tests.
- Improve current exchange rate pagination.
- Complete Dari localization and RTL layout.
- Optimize frontend bundle size during M13.
- Complete independent accounting and security validation before production use.

### M05 Validation

- Backend regression: 1447 tests passed.
- Frontend tests: 165 tests passed.
- Production build: passed.
- Browser buy/sell integration: passed.
- Treasury balance verification: passed.
- Accounting journal verification: passed.
- Read-only API role permissions: passed.

## M06 - Partner Management Follow-up

- Implement authorized partner ledger posting during M07.
- Protect general partner receivable and payable accounts.
- Implement partner settlement and reconciliation workflows.
- Add partner account concurrency regression tests.
- Improve duplicate currency filtering across pagination.
- Add dedicated partner frontend component tests.
- Complete browser editing and search verification.
- Improve Dari localization and RTL layout.
- Complete independent accounting and security validation before production use.

### M06 Validation

- Backend regression: 1463 tests passed.
- Frontend regression: 165 tests passed.
- TypeScript compilation: passed.
- ESLint: passed.
- Production build: passed.
- Browser partner creation: passed.
- Dedicated currency account creation: passed.
- Partner balance calculations: passed.
- Direct ledger posting protection: passed.
- Test data rollback: passed.

## M07 - Remittance Management Follow-up

- Implement partner settlement and reconciliation workflows.
- Resolve stale treasury sessions that cannot complete required cash counts after their business date.
- Add server-backed commission preview locking or version verification.
- Improve unresolved transaction recovery after browser reload.
- Strengthen cross-tab operation coordination.
- Extend frontend coverage for concurrent requests and interrupted connections.
- Complete Dari localization and RTL layout for remittance screens.
- Add printable remittance receipts during the reporting and printing milestone.
- Optimize frontend bundle size through code splitting.
- Use the remaining M07 development test records for verification only.
- Complete independent accounting and security validation before production use.

### M07 Validation

- Backend regression: 1543 tests passed.
- Frontend regression: 204 tests passed across 10 test files.
- Dedicated remittance frontend tests: 39 passed.
- TypeScript compilation: passed.
- ESLint: passed.
- Production build: passed.
- Django system check: passed.
- Migration consistency: passed.
- Commission rule creation and calculation: passed.
- Independent incoming and outgoing numbering: passed.
- Incoming registration and payout: passed.
- Incoming cancellation and accounting reversal: passed.
- Outgoing registration and confirmation: passed.
- Outgoing cancellation and full refund: passed.
- Treasury balance verification: passed.
- Partner receivable and payable verification: passed.
- Journal and allocation reversal verification: passed.
- Recovery storage and verification tests: passed.
- Kabul business-date tests: passed.
- Financial component permission and operation guards: passed.
- Recorded remittance status refresh component test: passed.

### M07 Browser Test Results

- Incoming AFN cancellation restored partner balance to zero.
- Incoming USD payout recorded 98 USD cash out.
- Outgoing USD registration recorded 102 USD cash in.
- Outgoing confirmation preserved the recorded payment.
- Outgoing cancellation refunded the full 102 USD.
- Final USD treasury balance: 1004 USD.
- Final USD partner receivable: 99 USD.
- Final USD partner payable: 101 USD.
- Final USD partner net balance: -2 USD.

These results were obtained using development test data.
They do not constitute production financial certification.

## M08 - Customer Management Follow-up

- Add customer and customer currency account activation and deactivation workflows.
- Improve duplicate currency filtering across pagination.
- Add broader customer management browser and concurrency tests.
- Evaluate loan maturity dates and historical outstanding balance reporting.
- Extend customer transaction recovery and multi-tab coordination.
- Provide an authorized recovery workflow for outdated treasury sessions.
- Complete Dari localization and RTL layout improvements.
- Complete independent accounting and security validation before production use.

### M08 Validation

- Backend regression: 1636 tests passed.
- Frontend regression: 239 tests passed.
- Dedicated customer backend tests: 93 passed.
- Dedicated customer frontend tests: 35 passed.
- Customer registration: passed.
- Dedicated currency account creation: passed.
- Customer deposits: passed.
- Customer withdrawals: passed.
- Loan issuance: passed.
- Partial loan repayment: passed.
- Transaction reversal: passed.
- Original transaction preservation: passed.
- Customer balance verification: passed.
- Accounting journal integration: passed.
- Treasury cash movement verification: passed.
- Development cash session reconciliation and closing: passed.

### Development Test Results

- Customer: M08TEST.
- Currency: EUR.
- Deposit: 500 EUR.
- Withdrawal: 100 EUR.
- Loan: 200 EUR.
- Repayment: 50 EUR.
- Repayment reversal: 50 EUR.
- Final customer deposits: 400 EUR.
- Final receivables: 200 EUR.
- Final treasury balance: 200 EUR.
- Closing discrepancy: 0 EUR.
- Test session closed successfully.
- Development transaction records preserved for audit.

## M09 - Income and Expense Management

### Implemented

- Configurable income and expense categories.
- English and Dari category names.
- Category activation and deactivation.
- Multi-currency cash income and expense registration.
- Atomic treasury and accounting integration.
- Other income ledger accounts under group 4300.
- Operating expense ledger integration under group 5100.
- Immutable financial records and separate reversing transactions.
- Database-level financial integrity protections.
- Transaction reference idempotency.
- Current Kabul business-date validation.
- Opening and closing cash-count requirements.
- Cash availability validation.
- Role-based REST API permissions.
- Frontend transaction recovery and safe retry.
- Transaction history, filters, pagination and details.
- Light and dark mode compatibility.

### Validation

- Full backend regression suite: 1732 tests passed.
- Full frontend regression suite: 285 tests passed.
- Total automated tests: 2017 passed.
- Dedicated M09 frontend tests: 46 passed.
- TypeScript compilation: passed.
- ESLint: passed.
- Production build: passed.
- Django system check: passed.
- Migration consistency: passed.
- Browser income and expense registration: passed.
- Browser income and expense reversals: passed.
- Treasury balance reconciliation: passed.
- All four test journals posted and balanced.
- Original financial records preserved.

### Remaining technical backlog

- Independent accounting and security review before production use.
- Extend end-to-end browser tests for network failures,
  concurrent operators and recovery workflows.
- Browser recovery storage is not an atomic cross-tab lock.
  Backend idempotency remains authoritative for matching references.
- Unresolved recovery records after page reload require
  verification or an authorized reconciliation procedure.
- Improve operator-facing recovery diagnostics and
  administrative recovery tools.
- Consolidate duplicated financial form and recovery logic.
- Improve frontend bundle size through route-level code splitting.
- Complete Dari localization and accessibility review.
- Include comprehensive income and expense reporting
  in the reporting milestone.
- Distinguish categorized M09 transactions from complete
  ledger-level income and expense totals.
- Existing operating expense ledger postings outside M09
  remain supported and must be included in financial reports.
- Review direct managed-income posting error messages
  for improved operator feedback.

## M10 - Accounting Journal and Ledger

### Completed implementation

- Read-only General Journal interface.
- Journal search, filtering, ordering and pagination.
- Journal entry details and individual accounting lines.
- Exact decimal journal totals calculated independently per currency.
- Original journal navigation for linked accounting reversals.
- Chart of Accounts with account hierarchy, currency and status filters.
- Current and historical balances for individual posting accounts.
- General Ledger statements with inclusive date-range filtering.
- Opening balances, period debits, credits and net movements.
- Running balances preserved across pagination.
- Closing balances and full-period totals.
- Historical inspection of inactive posting accounts.
- Exclusion of draft entries from financial ledger balances.
- Role-based API and frontend access controls.
- Read-only access to existing financial records.

### Validation completed

- Full backend regression suite: 1770 tests passed.
- Full frontend regression suite: 328 tests passed.
- Total automated tests: 2098 passed.
- Dedicated M10 backend tests: 38 passed.
- Dedicated M10 frontend tests: 43 passed.
- Django system check: passed.
- Migration consistency: passed.
- TypeScript compilation: passed.
- ESLint: passed.
- Production build: passed.
- Browser journal filtering and account balance validation: passed.
- PKR ledger movements and running balances: verified.
- EUR historical opening and closing balances: verified.

### Remaining technical backlog

- Investigate route-level code splitting and frontend bundle optimization.
- Improve searchable account selection for large charts of accounts.
- Evaluate snapshot consistency across separate paginated requests
  during concurrent financial posting.
- Benchmark ledger queries using large production-like datasets.
- Preserve currency separation in future consolidated reports.
- Improve source-module navigation for treasury-generated journals.
- Add localized Arabic-script and Dari accounting terminology.
- Implement financial reporting and export functionality in M11.
- Manual accounting adjustments remain outside the M10 frontend scope.
- Complete independent accounting correctness and security reviews
  before production deployment.

M10 is implementation-complete and regression-tested.
Production readiness remains subject to independent validation.

## M11 - Financial Reports

### Implementation completed

- Multi-currency trial balance with historical reporting.
- Period-based profit and loss statements.
- Historical balance sheets and equity reconciliation.
- Daily financial reports and cash ledger reconciliation.
- Read-only accounting-based report generation.
- Secure REST APIs with role-based permissions.
- Strict report parameter validation.
- Currency-specific reporting without cross-currency aggregation.
- Historical reporting for inactive currencies and accounts.
- Typed frontend API services and report query hooks.
- Unified financial reporting interface.
- Currency and date filters.
- Optional inclusion of unused accounts.
- Printable financial statements and browser-based PDF saving.
- CSV export with decimal precision preservation.
- CSV spreadsheet formula-injection protection.
- Loading, validation, error and retry handling.
- User-specific report state isolation.

### Validation completed

- 18 trial balance service tests.
- 18 profit and loss service tests.
- 19 balance sheet service tests.
- 18 daily financial report service tests.
- 24 financial reporting API tests.
- 33 CSV export and security tests.
- 28 financial reporting interface tests.
- Manual verification of financial reports.
- Manual verification of CSV export and PDF printing.
- Full backend regression: 1,867 tests passed.
- Full frontend regression: 389 tests passed.
- Combined automated tests: 2,256 passed.
- Production build and ESLint passed.
- Django system check passed.
- No pending model migrations.

### Technical backlog and limitations

- Consolidated reporting with exchange-rate conversion remains outside M11.
- Historical reports use current account and currency metadata.
- Formal accounting period closing and year-end procedures remain outside M11.
- Daily cash reports represent ledger balances, not physical cash counts.
- Browser print settings may affect PDF orientation and page formatting.
- CSV files preserve raw decimal strings, but spreadsheet applications may
  automatically change formatting or precision when opening them.
- Exported financial information must be handled securely by users.
- Frontend bundle optimization and route-level code splitting remain pending.
- Independent accounting review and production acceptance testing remain required.

## M12 - User Management

Status: Implemented and validated.

### Implemented functionality

- Owner-authorized user directory and account registration.
- User search, filtering, pagination and profile editing.
- Role management for owner, manager, accountant, cashier and viewer.
- Account activation and deactivation.
- Administrative password reset.
- Self-service password changes for active users.
- Password validation and rate-limited password management APIs.
- Session revision protection and session invalidation.
- Protection against modifying privileged Django administrative accounts.
- Prevention of unsafe self-administration operations.
- Protected frontend queries and CSRF-protected API requests.
- Duplicate submission protection and credential field clearing.
- Reauthentication following personal password changes.
- Persistent browser theme preferences.
- Dari account-menu compatibility.

### Validation

- Full backend regression suite: 2,008 tests passed.
- Full frontend regression suite: 447 tests passed across 21 test files.
- Total automated tests: 2,455 passed.
- New M12 backend tests: 141.
- New M12 frontend tests: 58.
- Django system checks passed.
- Migration consistency checks passed.
- TypeScript and Vite production build passed.
- ESLint passed.
- Manual user management and password workflows verified.

### Technical backlog and operational considerations

- Introduce dedicated user-management audit event records.
- Review production password policies and administrative reset procedures.
- Consider mandatory password changes after administrative resets.
- Review distributed rate-limiting requirements for future deployments.
- Session revocation takes effect on subsequent authenticated requests;
  already-running requests are not automatically interrupted.
- Direct database and Django administrative changes require separate
  operational controls.
- Theme preferences are stored per browser, not per user account.
- Complete Dari localization of remaining English interfaces.
- Review HTTPS and secure cookie settings before production deployment.
- Address frontend bundle size through route-level code splitting.
- Complete production backup, recovery and deployment validation.

## M13 - System Settings

Status: Implemented and validated.

### Implemented functionality

- Singleton system configuration with database constraints.
- English and Dari business names.
- Business address and contact information.
- Configurable receipt footer.
- Optional default currency preference.
- Owner-only configuration management.
- Atomic configuration updates.
- Database-level concurrent update protection.
- Revision-based optimistic concurrency control.
- Last-modified user and timestamp tracking.
- Strict JSON validation and CSRF-protected REST API.
- Decimal revision strings to preserve integer precision.
- Paginated active currency selection.
- Unsaved changes detection.
- Confirmation before discarding or reloading edits.
- Conflict recovery and duplicate submission protection.
- Light and dark mode compatibility.

### Validation

- Model tests: 20 passed.
- Configuration service tests: 34 passed.
- REST API tests: 35 passed.
- Frontend settings tests: 32 passed.
- Total new M13 tests: 121.
- Full backend regression suite: 2,097 tests passed.
- Full frontend regression suite: 479 tests passed.
- Total automated tests: 2,576 passed.
- Django system checks passed.
- Migration consistency checks passed.
- Production build and ESLint passed.
- Manual Settings interface testing completed.

### Technical backlog

- Integrate saved business identity and receipt footer into receipt templates.
- Integrate default currency preferences into relevant transaction forms.
- Add internal route-navigation protection for unsaved settings changes.
- Consider dedicated configuration change audit history.
- Review inactive default currency handling across future integrations.
- Complete Dari localization.
- Implement route-level frontend code splitting.
- Complete production deployment, backup and recovery verification.

System settings are business preferences and do not modify
existing financial transactions, accounting balances or ledger records.

## M14 - Dashboard

Status: Implemented and validated.

### Implemented functionality

- Read-only dashboard application.
- Multi-currency financial aggregation.
- Treasury ledger balances by currency.
- Open and closed cash session statistics.
- Earlier open cash session warnings.
- Daily exchange activity by currency pair.
- Buy and sell transaction summaries.
- Daily remittance registration summaries.
- Outstanding remittance statistics.
- Customer receivable and payable balances.
- Partner receivable and payable balances.
- Daily revenue, expenses and net profit.
- Seven-day currency-specific financial trends.
- Recent treasury, exchange and remittance activity.
- Secure dashboard REST API.
- PostgreSQL repeatable-read and read-only snapshots.
- Server-side module permission enforcement.
- Session revision protection.
- Exact monetary decimal serialization.
- Private and non-cacheable API responses.
- Protected frontend query hooks.
- Responsive financial cards and tables.
- Currency-selectable financial charts.
- Manual refresh and connection recovery.
- Light and dark mode compatibility.

### Validation

- Dashboard service tests: 22 passed.
- Transaction integration tests: 10 passed.
- REST API tests: 23 passed.
- Frontend dashboard tests: 31 passed.
- Total new M14 tests: 86.
- Full backend regression suite: 2,152 tests passed.
- Full frontend regression suite: 510 tests passed.
- Total automated tests: 2,662 passed.
- Django system checks passed.
- Migration consistency checks passed.
- Production build and ESLint passed.
- Manual dashboard inspection completed.

### Technical backlog

- Complete Dari localization.
- Improve dashboard accessibility and visual refinement.
- Consider historical dashboard filtering.
- Optimize aggregation performance for large datasets.
- Consider configurable chart periods.
- Implement route-level frontend code splitting.
- Complete business identity and receipt integration.
- Complete production deployment and backup verification.

Dashboard financial amounts remain separated by currency.

Treasury balances represent accounting ledger balances,
not physical cash counts.

Remittance summaries use current transaction statuses.
Recent activity is limited to ten records per module.

The dashboard does not create or modify financial
transactions, accounting records or ledger balances.
