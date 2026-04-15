"""Auth module for sample project."""


def login(username, password):
    """Login handler."""
    validated = validate(username, password)
    if validated:
        return True
    return False


def validate(username, password):
    """Validate credentials."""
    return bool(username and password)


def logout():
    """Logout handler."""
    return True
