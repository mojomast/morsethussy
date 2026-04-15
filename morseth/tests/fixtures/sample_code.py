"""Sample Python code for testing AST parsing."""


def helper_util():
    """A standalone utility function."""
    return 42


def process_data(data):
    """Process some data."""
    validated = validate(data)
    return transform(validated)


def validate(data):
    """Validate input data."""
    if not data:
        raise ValueError("Empty data")
    return True


def transform(data):
    """Transform validated data."""
    return str(data)


class DataProcessor:
    """A class for data processing."""

    def __init__(self, config):
        self.config = config

    def process(self, data):
        validated = self.validate(data)
        return self.transform(validated)

    def validate(self, data):
        return bool(data)

    def transform(self, data):
        return {"result": data}


class CircularA:
    """Class with circular dependency."""

    def method_a(self):
        b = CircularB()
        return b.method_b()

    def helper_a(self):
        return True


class CircularB:
    """Class with circular dependency."""

    def method_b(self):
        a = CircularA()
        return a.method_a()

    def helper_b(self):
        return True
