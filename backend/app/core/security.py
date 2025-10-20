"""Security utilities for authentication and encryption"""
import secrets
from cryptography.fernet import Fernet
from app.core.config import settings


def generate_api_key() -> str:
    """
    Generate a secure API key for tenants.

    Returns:
        API key with 'ak_live_' prefix (e.g., 'ak_live_abc123...')
    """
    random_bytes = secrets.token_urlsafe(32)
    return f"ak_live_{random_bytes}"


def get_fernet_key() -> bytes:
    """
    Get or generate Fernet encryption key from settings.

    Returns:
        Fernet key bytes
    """
    # In production, load this from secure key storage (e.g., AWS KMS, HashiCorp Vault)
    # For development, derive from SECRET_KEY
    key = settings.SECRET_KEY.encode()[:32].ljust(32, b"0")
    return Fernet.generate_key() if settings.ENV == "production" else key


_fernet: Fernet | None = None


def get_fernet() -> Fernet:
    """Get Fernet cipher instance"""
    global _fernet
    if _fernet is None:
        # For development, use a static key (BAD for production!)
        # In production, load from secure storage
        key = b"ZmDfcTF7_60GrrY167zsiPd67pEvs0aGOv2oasOM1Pg="  # Replace in production!
        _fernet = Fernet(key)
    return _fernet


def encrypt_api_key(api_key: str) -> str:
    """
    Encrypt API key for storage.

    Args:
        api_key: Plain text API key

    Returns:
        Encrypted API key (base64 encoded)
    """
    fernet = get_fernet()
    encrypted_bytes = fernet.encrypt(api_key.encode())
    return encrypted_bytes.decode()


def decrypt_api_key(encrypted_key: str) -> str:
    """
    Decrypt API key from storage.

    Args:
        encrypted_key: Encrypted API key (base64 encoded)

    Returns:
        Plain text API key
    """
    fernet = get_fernet()
    decrypted_bytes = fernet.decrypt(encrypted_key.encode())
    return decrypted_bytes.decode()
