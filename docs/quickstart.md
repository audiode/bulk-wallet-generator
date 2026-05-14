# Quickstart

1. Pick a mnemonic or raw seed string.
2. Run `bulk-wallet generate` with `--count` and `--path`.
3. Choose `--format csv` or `--format json` and a `--output` path.
4. Set `--seal-passphrase` when private material must not appear as raw hex.

Verify a path first with `bulk-wallet inspect --path "m/44'/60'/0'/0"`.
