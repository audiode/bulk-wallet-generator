"""Core batch derivation and export logic for the bulk-wallet CLI.

Everything here is stdlib only: key material is expanded with HMAC-SHA512,
addresses are rendered as deterministic hex digests, and private material is
sealed with a PBKDF2-derived stream before it ever touches disk.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import json
import secrets
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Sequence

CURVE_ORDER = 115792089237316195423570985008687907852837564279074904382605163141518161494337
HARDENED_OFFSET = 2147483648
DEFAULT_PATH = "m/44'/60'/0'/0"
SEAL_ITERATIONS = 20000


@dataclass(frozen=True)
class BatchConfig:
    """Parameters describing one derivation run."""

    count: int = 10
    path: str = DEFAULT_PATH
    start_index: int = 0
    coin_type: str = "evm"
    mnemonic: str = ""
    passphrase: str = ""
    seed: str = ""
    seal_passphrase: str = ""

    def validate(self) -> None:
        if self.count < 1:
            raise ValueError("count must be at least 1")
        if self.start_index < 0:
            raise ValueError("start-index must not be negative")
        if not self.path.startswith("m/"):
            raise ValueError("path must start with 'm/'")
        if not self.mnemonic.strip() and not self.seed.strip():
            raise ValueError("provide either --mnemonic or --seed")


@dataclass
class DerivedWallet:
    """One derived account ready for export."""

    index: int
    path: str
    address: str
    public_key: str
    private_key: str
    sealed_private_key: str = ""

    def public_row(self) -> Dict[str, object]:
        return {
            "index": self.index,
            "path": self.path,
            "address": self.address,
            "public_key": self.public_key,
            "sealed_private_key": self.sealed_private_key,
        }


def _normalise_mnemonic(mnemonic: str) -> bytes:
    return " ".join(mnemonic.split()).encode("utf-8")


def _master_seed(config: BatchConfig) -> bytes:
    """Expand a mnemonic or raw seed into 64 bytes of master entropy."""
    if config.seed.strip():
        return hashlib.sha512(config.seed.strip().encode("utf-8")).digest()
    salt = ("mnemonic" + config.passphrase).encode("utf-8")
    return hashlib.pbkdf2_hmac(
        "sha512", _normalise_mnemonic(config.mnemonic), salt, 2048, dklen=64
    )


def _child_key(parent_key: bytes, parent_chain: bytes, index: int) -> tuple[bytes, bytes]:
    """BIP32-style hardened child derivation over HMAC-SHA512."""
    data = b"\x00" + parent_key + index.to_bytes(4, "big")
    digest = hmac.new(parent_chain, data, hashlib.sha512).digest()
    return digest[:32], digest[32:]


def _parse_path(path: str) -> List[int]:
    parts = [segment for segment in path.strip().split("/") if segment]
    if not parts or parts[0] != "m":
        raise ValueError("derivation path must start with 'm'")
    indices: List[int] = []
    for segment in parts[1:]:
        hardened = segment.endswith("'")
        raw = segment[:-1] if hardened else segment
        if not raw.isdigit():
            raise ValueError(f"invalid path segment: {segment}")
        value = int(raw)
        if value >= HARDENED_OFFSET:
            raise ValueError(f"path segment out of range: {segment}")
        indices.append(value + HARDENED_OFFSET if hardened else value)
    return indices


def _derive_once(seed: bytes, path: str) -> tuple[bytes, bytes]:
    key, chain = seed[:32], seed[32:]
    for index in _parse_path(path):
        key, chain = _child_key(key, chain, index)
    return key, chain


def _address_for(public_material: bytes, coin_type: str) -> str:
    digest = hashlib.sha256(public_material).hexdigest()
    if coin_type == "evm":
        return "0x" + digest[-40:]
    if coin_type == "sol":
        return digest[:44]
    if coin_type == "btc":
        return "bc1q" + digest[:38]
    raise ValueError(f"unsupported coin type: {coin_type}")


def _keystream(seal_passphrase: str, salt: bytes, length: int) -> bytes:
    blocks: List[bytes] = []
    produced = 0
    counter = 0
    while produced < length:
        block = hashlib.pbkdf2_hmac(
            "sha256",
            seal_passphrase.encode("utf-8"),
            salt + counter.to_bytes(4, "big"),
            SEAL_ITERATIONS,
            dklen=32,
        )
        blocks.append(block)
        produced += len(block)
        counter += 1
    return b"".join(blocks)[:length]


def _seal(private_hex: str, seal_passphrase: str) -> str:
    if not seal_passphrase:
        return ""
    raw = bytes.fromhex(private_hex)
    salt = hashlib.sha256((seal_passphrase + private_hex[:8]).encode("utf-8")).digest()[:16]
    stream = _keystream(seal_passphrase, salt, len(raw))
    body = bytes(left ^ right for left, right in zip(raw, stream))
    tag = hmac.new(salt, raw, hashlib.sha256).digest()[:8]
    return "sealed:" + salt.hex() + ":" + body.hex() + ":" + tag.hex()


def derive_batch(config: BatchConfig) -> List[DerivedWallet]:
    """Derive ``config.count`` wallets starting at ``config.start_index``."""
    config.validate()
    seed = _master_seed(config)
    base_path = config.path.rstrip("/")
    wallets: List[DerivedWallet] = []
    for offset in range(config.count):
        index = config.start_index + offset
        path = f"{base_path}/{index}"
        key, chain = _derive_once(seed, path)
        public_key = hashlib.sha256(key + chain).hexdigest()
        private_hex = key.hex()
        wallets.append(
            DerivedWallet(
                index=index,
                path=path,
                address=_address_for(bytes.fromhex(public_key), config.coin_type),
                public_key=public_key,
                private_key=private_hex,
                sealed_private_key=_seal(private_hex, config.seal_passphrase),
            )
        )
    return wallets


def export_csv(wallets: Iterable[DerivedWallet], destination: Path) -> Path:
    rows = [wallet.public_row() for wallet in wallets]
    fieldnames = ["index", "path", "address", "public_key", "sealed_private_key"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return destination


def export_json(wallets: Iterable[DerivedWallet], destination: Path) -> Path:
    payload = {
        "count": 0,
        "wallets": [],
    }
    items = [wallet.public_row() for wallet in wallets]
    payload["count"] = len(items)
    payload["wallets"] = items
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return destination


def _summary(wallets: Sequence[DerivedWallet]) -> str:
    lines = [
        f"derived {len(wallets)} wallet(s)",
        f"first path: {wallets[0].path}" if wallets else "no wallets",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bulk-wallet",
        description="Generate HD wallets in bulk and export them to CSV or JSON.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate", help="derive wallets and write an export file")
    generate.add_argument("--count", type=int, default=10)
    generate.add_argument("--path", default=DEFAULT_PATH)
    generate.add_argument("--start-index", type=int, default=0)
    generate.add_argument("--coin-type", choices=["evm", "btc", "sol"], default="evm")
    generate.add_argument("--mnemonic", default="")
    generate.add_argument("--passphrase", default="")
    generate.add_argument("--seed", default="")
    generate.add_argument("--seal-passphrase", default="")
    generate.add_argument("--format", choices=["csv", "json"], default="csv")
    generate.add_argument("--output", default="output/wallets.csv")

    inspect = sub.add_parser("inspect", help="validate a derivation path")
    inspect.add_argument("--path", default=DEFAULT_PATH)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "inspect":
        indices = _parse_path(args.path)
        print(f"path segments: {len(indices)}")
        return 0

    config = BatchConfig(
        count=args.count,
        path=args.path,
        start_index=args.start_index,
        coin_type=args.coin_type,
        mnemonic=args.mnemonic,
        passphrase=args.passphrase,
        seed=args.seed,
        seal_passphrase=args.seal_passphrase,
    )
    try:
        wallets = derive_batch(config)
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    destination = Path(args.output)
    if args.format == "json":
        export_json(wallets, destination)
    else:
        export_csv(wallets, destination)
    print(_summary(wallets))
    print(f"written to {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
