class VaultError(Exception):
    """Base error for vault operations."""


class VaultAlreadyExistsError(VaultError):
    """Raised when trying to create a vault that already exists."""


class VaultNotFoundError(VaultError):
    """Raised when a vault file does not exist."""


class VaultAuthError(VaultError):
    """Raised when vault authentication/decryption fails."""


class VaultIntegrityError(VaultError):
    """Raised when vault data is malformed or tampered."""


class EntryNotFoundError(VaultError):
    """Raised when an entry cannot be found by id."""
