"""Bulk Wallet Generator package.

Produces many hierarchical-deterministic wallets in a single run and exports
addresses, public keys and encrypted private material to CSV or JSON.
"""

from .runner import (
    BatchConfig,
    DerivedWallet,
    derive_batch,
    export_csv,
    export_json,
    main,
)

__all__ = [
    "BatchConfig",
    "DerivedWallet",
    "derive_batch",
    "export_csv",
    "export_json",
    "main",
]

__version__ = "1.0.0"
