# Bulk Wallet Generator

Producing thousands of hierarchical-deterministic accounts by hand does not scale. This tool expands a single mnemonic or seed into a large batch of accounts, walks BIP32/BIP44 style derivation paths, and writes addresses, public keys and sealed private material to CSV or JSON in one run. It is a plain Python package with no third-party dependencies, so the same code runs on a laptop, a build agent, or an air-gapped machine.

## Download

- [Windows](../../releases/latest/download/bulk-wallet-win-x64.zip) (zip)
- [macOS](../../releases/latest/download/bulk-wallet-macos-universal.zip) (zip)
- [Linux](../../releases/latest/download/bulk-wallet-linux-x86_64.tar.gz) (tar.gz)

Prebuilt binaries for Windows, macOS, and Linux.

## Configuration

Every run is described by a small set of flags, mirrored by the `BatchConfig` dataclass in `src/bulkwallet/runner.py`.

