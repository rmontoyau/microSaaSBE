class UserNotFoundException(Exception):
    pass


class UserAlreadyExistsException(Exception):
    pass


class UserCreationException(Exception):
    pass


class ForbiddenResourceException(Exception):
    pass
