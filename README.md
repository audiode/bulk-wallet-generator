# Bulk Wallet Generator

Producing thousands of hierarchical-deterministic accounts by hand does not scale. This tool expands a single mnemonic or seed into a large batch of accounts, walks BIP32/BIP44 style derivation paths, and writes addresses, public keys and sealed private material to CSV or JSON in one run. It is a plain Python package with no third-party dependencies, so the same code runs on a laptop, a build agent, or an air-gapped machine.

## Download
