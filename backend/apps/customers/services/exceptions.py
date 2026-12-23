class CustomerError(Exception):
    pass


class CustomerPermissionError(CustomerError):
    pass


class CustomerValidationError(CustomerError):
    pass


class CustomerNotFoundError(CustomerError):
    pass


class CustomerConflictError(CustomerError):
    pass
