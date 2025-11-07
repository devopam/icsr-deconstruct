"""Checksum utilities for file integrity."""

import hashlib


def calculate_checksum(content: str, algorithm: str = "sha256") -> str:
    """
    Calculate checksum of content.

    Args:
        content: Content to hash
        algorithm: Hash algorithm (md5, sha1, sha256, sha512)

    Returns:
        Hexadecimal hash string
    """
    if algorithm == "md5":
        hasher = hashlib.md5()
    elif algorithm == "sha1":
        hasher = hashlib.sha1()
    elif algorithm == "sha256":
        hasher = hashlib.sha256()
    elif algorithm == "sha512":
        hasher = hashlib.sha512()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")

    hasher.update(content.encode("utf-8"))
    return hasher.hexdigest()
