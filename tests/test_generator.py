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
        self.assertEqual([w.address for w in first], [w.address for w in second])
        self.assertEqual([w.path for w in first], [w.path for w in second])
        self.assertEqual(len({w.address for w in first}), 3)
        self.assertTrue(first[0].address.startswith("0x"))
        self.assertEqual(len(first[0].address), 42)

    def test_sealed_private_key_hides_raw_hex(self) -> None:
        config = BatchConfig(
            count=2,
            mnemonic=SAMPLE_MNEMONIC,
            seal_passphrase="batch-export",
        )
        wallets = derive_batch(config)
        for wallet in wallets:
            self.assertTrue(wallet.sealed_private_key.startswith("sealed:"))
            self.assertNotIn(wallet.private_key, wallet.sealed_private_key)

    def test_exports_round_trip(self) -> None:
        wallets = derive_batch(BatchConfig(count=4, mnemonic=SAMPLE_MNEMONIC))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            csv_path = export_csv(wallets, base / "wallets.csv")
            json_path = export_json(wallets, base / "wallets.json")

            with csv_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["path"], wallets[0].path)

            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["count"], 4)
            self.assertEqual(payload["wallets"][1]["address"], wallets[1].address)

    def test_rejects_missing_seed_material(self) -> None:
        with self.assertRaises(ValueError):
            derive_batch(BatchConfig(count=1))


if __name__ == "__main__":
    unittest.main()
