# VaultForge Core (Clean-Room Educational Reimplementation)

VaultForge Core is a simplified, from-scratch educational reimplementation inspired by the **offline encrypted credential vault** concept popularized by KeePassXC.

It deliberately focuses on a compact, testable core:
- Encrypted local vault file (AES-256-GCM + scrypt-based key derivation)
- Credential entry CRUD (title, username, password, URL, notes, tags)
- Search across key fields
- Password generation utility
- Command-line workflow for automation and demos

## Why Python instead of original C++?

KeePassXC is a mature C++/Qt desktop application with extensive GUI and platform integrations. For this daily clean-room educational pipeline, Python was chosen to:
- Deliver a fully testable core quickly without copying architecture
- Keep implementation readable for learning/security review
- Provide cross-platform CI + binary packaging (Linux + Windows)

## Scope included

- `vaultforge/crypto_layer.py` – key derivation + authenticated encryption
- `vaultforge/store.py` – vault persistence + entry lifecycle
- `vaultforge/passwords.py` – random password generation
- `vaultforge/cli.py` – CLI (`init`, `add`, `list`, `show`, `find`, `update`, `remove`, `genpass`)
- `tests/` – unit and integration-style tests for behavior + edge cases

## Intentionally out of scope

- KDBX format compatibility
- Desktop GUI
- Browser integration / auto-type
- YubiKey, passkeys, TOTP, attachment storage
- Password health reports and cloud sync helpers

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install pytest
```

Initialize a vault:

```bash
vaultforge init --vault ./demo.vf --master "change-me"
```

Add an entry:

```bash
vaultforge add \
  --vault ./demo.vf \
  --master "change-me" \
  --title "GitHub" \
  --username "rene" \
  --generate --length 24 \
  --url "https://github.com" \
  --tag work
```

List entries:

```bash
vaultforge list --vault ./demo.vf --master "change-me"
```

## Testing

```bash
pytest
```

## Release binaries (GitHub Actions)

On tag push (`v*`), `.github/workflows/release.yml` builds and attaches:
- `vaultforge-linux-x64`
- `vaultforge-windows-x64.exe`

It then creates/updates the GitHub release automatically.
