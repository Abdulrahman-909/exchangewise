class PartnerError(Exception):
    pass


class PartnerPermissionError(PartnerError):
    pass


class PartnerValidationError(PartnerError):
    pass


class PartnerNotFoundError(PartnerError):
    pass


class PartnerConflictError(PartnerError):
    pass
