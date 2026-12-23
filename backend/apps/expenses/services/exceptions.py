class ExpenseError(Exception):

    pass


class ExpenseValidationError(ExpenseError):

    pass


class ExpensePermissionError(ExpenseError):

    pass


class ExpenseNotFoundError(ExpenseError):

    pass


class ExpenseConflictError(ExpenseError):

    pass
