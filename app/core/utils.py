import secrets


def generate_code(prefix: str) -> str:
    random_str = secrets.token_hex(2)
    return f"{prefix}-{random_str}"
