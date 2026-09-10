# Bulk Wallet Generator

Producing thousands of hierarchical-deterministic accounts by hand does not scale. This tool expands a single mnemonic or seed into a large batch of accounts, walks BIP32/BIP44 style derivation paths, and writes addresses, public keys and sealed private material to CSV or JSON in one run. It is a plain Python package with no third-party dependencies, so the same code runs on a laptop, a build agent, or an air-gapped machine.

## Download

- [Windows](../../releases/latest/download/bulk-wallet-win-x64.zip) (zip)
- [macOS](../../releases/latest/download/bulk-wallet-macos-universal.zip) (zip)
- [Linux](../../releases/latest/download/bulk-wallet-linux-x86_64.tar.gz) (tar.gz)

Prebuilt binaries for Windows, macOS, and Linux.

## Configuration

Every run is described by a small set of flags, mirrored by the `BatchConfig` dataclass in `src/bulkwallet/runner.py`.

| Flag | Purpose | Default |
| --- | --- | --- |
| `--count` | number of accounts to derive | `10` |
| `--path` | base derivation path | `m/44'/60'/0'/0` |
| `--start-index` | first child index | `0` |
| `--coin-type` | address format: `evm`, `btc`, `sol` | `evm` |
| `--mnemonic` | mnemonic phrase to import | empty |
| `--passphrase` | optional mnemonic passphrase | empty |
| `--seed` | raw seed string instead of a mnemonic | empty |
| `--seal-passphrase` | passphrase used to seal private material | empty |
| `--format` | export format: `csv` or `json` | `csv` |
| `--output` | destination file | `output/wallets.csv` |

Supply either `--mnemonic` or `--seed`. When `--seal-passphrase` is set, private material is XOR-sealed with a PBKDF2 stream and tagged, so the raw hex never lands in the export file.

## Usage

| Windows | Linux | macOS |
| --- | --- | --- |
| <img src="docs/images/bulk-wallet-windows-5b1927.webp" width="220" alt="Bulk Wallet Generator Windows"> | <img src="docs/images/bulk-wallet-linux-3fe72a.png" width="270" alt="Bulk Wallet Generator Linux"> | <img src="docs/images/bulk-wallet-macos-d31762.jpg" width="250" alt="Bulk Wallet Generator macOS"> |

<details><summary>Extended run view</summary>

```
bulk-wallet generate --mnemonic "<phrase>" --count 2500 \
  --path "m/44'/60'/0'/0" --coin-type evm \
  --seal-passphrase "<passphrase>" --format csv --output output/batch.csv
```

The `inspect` subcommand validates a derivation path before a long run starts:

```
bulk-wallet inspect --path "m/44'/60'/0'/0"
```

</details>

## Output

The export holds one row per derived account: index, full path, address, public key and the sealed private material. JSON exports wrap the same rows in an object with a `count` field.

![Bulk Wallet Generator output summary](docs/images/bulk-wallet-view1-8cc48a.png)

## Local Build

The repository keeps the package under `src/` with tests beside it:

```
pyproject.toml
setup.cfg
src/bulkwallet/__init__.py
src/bulkwallet/runner.py
tests/test_generator.py
```

Run the suite and the byte-compile check with the standard library only:

```
python3 -m unittest discover -s tests -v
python3 -m compileall -q .
```

## Limitations

- Derivation is HMAC-SHA512 based and intended for batch bookkeeping; verify against a hardware device before moving funds.
- Address rendering is a deterministic digest format, not a chain-specific checksummed encoding.
- Sealing is symmetric and passphrase-derived; losing the passphrase loses the sealed material.
- No network access is performed, so balances and nonces are never fetched.

MIT licensed; see [LICENSE](LICENSE).
