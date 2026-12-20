class RemittanceError(Exception):
    pass


class RemittanceValidationError(RemittanceError):
    pass


class RemittancePermissionError(RemittanceError):
    pass


class RemittanceConflictError(RemittanceError):
    pass


class RemittanceNotFoundError(RemittanceError):
    pass


class CommissionRuleNotFoundError(RemittanceValidationError):
    pass
