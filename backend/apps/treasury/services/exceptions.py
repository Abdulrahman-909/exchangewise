class TreasuryError(Exception):
    """Base exception for treasury operations."""


class TreasuryPermissionError(TreasuryError):
    """The user cannot perform the treasury operation."""


class TreasuryValidationError(TreasuryError):
    """The treasury operation contains invalid data."""


class CashRegisterNotFoundError(TreasuryError):
    """The requested cash register does not exist."""


class InvalidCashRegisterError(TreasuryValidationError):
    """The cash register is invalid."""


class InactiveCashRegisterError(InvalidCashRegisterError):
    """The cash register is inactive."""


class RegisterAccountNotFoundError(TreasuryError):
    """The requested register account does not exist."""


class InvalidRegisterAccountError(TreasuryValidationError):
    """The register account is invalid."""


class CashSessionNotFoundError(TreasuryError):
    """The requested cash session does not exist."""


class InvalidCashSessionError(TreasuryValidationError):
    """The cash session is invalid."""


class SessionAlreadyOpenError(InvalidCashSessionError):
    """The register already has an open session."""


class SessionAlreadyClosedError(InvalidCashSessionError):
    """The cash session has already been closed."""


class SessionNotOpenError(InvalidCashSessionError):
    """The operation requires an open cash session."""


class DuplicateDailySessionError(InvalidCashSessionError):
    """A session already exists for this business date."""


class InvalidCashAmountError(TreasuryValidationError):
    """The cash amount is invalid."""


class InvalidCashTransactionError(TreasuryValidationError):
    """The cash transaction is invalid."""


class CashTransactionNotFoundError(TreasuryError):
    """The requested cash transaction does not exist."""


class InsufficientCashBalanceError(TreasuryError):
    """The cash register has insufficient available balance."""


class DuplicateCashTransactionError(TreasuryError):
    """The cash transaction has already been recorded."""


class InvalidCashCountError(TreasuryValidationError):
    """The cash count is invalid."""


class DuplicateCashCountError(InvalidCashCountError):
    """The requested cash count already exists."""


class MissingCashCountError(InvalidCashCountError):
    """A required cash count is missing."""


class TreasuryAccountingError(TreasuryError):
    """The related accounting operation could not be completed."""
