# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.3] - 2027-01-01

### Added

- `ath_sdk.gap` subpackage: minimal runnable core of the GAP protocol stack
  (GAP-SPEC-002 V2.0.0 subset), including:
  - `gap.message`: GAP-Message v2.0 envelope — fixed-field validation,
    canonical-JSON fingerprint, standard response builder (pure functions).
  - `gap.did`: minimal DID implementation — DID document generation/parsing,
    HMAC-SHA256 sign/verify with constant-time comparison; keys are passed in
    per call and never persisted.
  - `gap.capabilities`: Agent Card ↔ capability registry entry mapping,
    capability lookup.
  - `gap.adapters`: A2A / MCP adapter stubs (interface + noop pure mappings,
    no network calls, no platform binding).
  - `gap.probe`: unified health probe (green/yellow/red + one-line note).
- `tests/test_gap_v01.py`: 16 new tests covering messages, DID, capability
  mapping, adapter stubs and the probe.
- `docs/gap-spec-002-archive.md`: sanitized external snapshot of the
  GAP-SPEC-002 specification text.

### Changed

- License metadata aligned to AGPL-3.0-or-later (dual-licensed with a
  commercial license; see README). Earlier releases were labeled Apache-2.0.
- Package build now includes the `ath_sdk.gap` subpackage.

## [0.1.2] - 2025-12

### Changed

- Maintenance release (see git history for details).

## [0.1.1] - 2025-12

### Changed

- Maintenance release (see git history for details).

## [0.1.0] - 2025-12

### Added

- Initial public release: ATH nine-step handshake client, MCP server,
  LangChain tool.
