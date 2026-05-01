"""Auth module — authentication disabled (open access)."""


def get_current_user():
    """No-op auth dependency. Returns a dummy user."""
    return "admin"
