"""Unit tests covering derivation, sealing and export behaviour."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bulkwallet.runner import (  # noqa: E402
    BatchConfig,
    derive_batch,
    export_csv,
    export_json,
)

SAMPLE_MNEMONIC = (
    "abandon ability able about above absent absorb abstract absurd abuse access accident"
)


class DerivationTests(unittest.TestCase):
    def test_derivation_is_deterministic(self) -> None:
        config = BatchConfig(count=3, mnemonic=SAMPLE_MNEMONIC, coin_type="evm")
        first = derive_batch(config)
        second = derive_batch(config)
