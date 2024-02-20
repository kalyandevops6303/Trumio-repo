import hashlib
from typing import Optional

import bcrypt


def sha256(text: Optional[str]):
    text = hashlib.sha256(text.encode())
    return text.hexdigest()


def sha1(text: Optional[str]):
    text = hashlib.sha1(text.encode())
    return text.hexdigest()


def sha512(text: Optional[str]):
    text = hashlib.sha512(text.encode())
    return text.hexdigest()


def hash_bcrypt(text: str) -> str:
    """
    Hashes a password using bcrypt.

    Args:
        text: The password to be hashed.

    Returns:
        The hashed password as a string.
    """
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(text.encode(), salt)
    return hashed_password.decode()
