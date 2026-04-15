"""Sample Python project for integration testing."""

from __future__ import annotations


def auth_login(username, password):
    """Authenticate a user."""
    validated = auth_validate(username, password)
    if validated:
        return db_query("users", username)
    return None


def auth_validate(username, password):
    """Validate credentials."""
    if not username or not password:
        return False
    return True


def db_query(table, key):
    """Query the database."""
    return {"table": table, "key": key}


def api_route(endpoint):
    """Route an API request."""
    result = middleware_cors(endpoint)
    return result


def middleware_cors(endpoint):
    """Apply CORS middleware."""
    return endpoint
