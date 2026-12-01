class AccountingError(Exception):
    """Base exception for accounting operations."""


class InvalidAccountError(AccountingError):
    """The account is invalid for the requested operation."""


class AccountNotFoundError(InvalidAccountError):
    """The requested account does not exist."""


class InactiveAccountError(InvalidAccountError):
    """The account is inactive."""


class NonPostableAccountError(InvalidAccountError):
    """The account does not allow journal postings."""


class InvalidCurrencyError(AccountingError):
    """The currency is invalid or inactive."""


class InvalidAmountError(AccountingError):
    """The transaction amount is invalid."""


class CurrencyPrecisionError(InvalidAmountError):
    """The amount exceeds the allowed currency precision."""


class UnbalancedEntryError(AccountingError):
    """Debit and credit totals are not balanced."""


class InvalidJournalEntryError(AccountingError):
    """The journal entry is invalid."""


class InvalidEntryStatusError(AccountingError):
    """The journal entry has an invalid status."""


class AlreadyPostedError(InvalidEntryStatusError):
    """The journal entry has already been posted."""


class AlreadyReversedError(InvalidEntryStatusError):
    """The journal entry has already been reversed."""


class DuplicateTransactionError(AccountingError):
    """The transaction has already been recorded."""


class AccountingPermissionError(AccountingError):
    """The user cannot perform the accounting operation."""


class InsufficientBalanceError(AccountingError):
    """The account has insufficient available balance."""


class InvalidReversalError(AccountingError):
    """The requested reversal is invalid."""
