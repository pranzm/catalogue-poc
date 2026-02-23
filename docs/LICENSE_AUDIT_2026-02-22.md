# License Audit Summary (2026-02-22)

## Scope

This audit covers the current application dependency footprint using local project artifacts:

- Frontend (`web/`): exact package metadata from `web/package-lock.json`
- Backend (`app/`): installed package metadata from local virtualenv `app/.venv`

Raw inventories generated for this audit:

- `docs/licenses/frontend-lockfile-licenses-2026-02-22.tsv`
- `docs/licenses/backend-venv-licenses-2026-02-22.tsv`

## Key Results

- No top-level repository license file (`LICENSE*`) was found in the project root.
- Frontend lockfile packages scanned: `283`
- Backend local venv packages scanned: `53`
- Backend runtime requirements (direct) are now permissive / weak-copyleft friendly (`MIT`, `BSD`, `Apache-2.0`, `HPND`, and `pypdfium2` mixed permissive terms).

## Frontend (Lockfile) License Distribution

Source: `web/package-lock.json`

- `MIT`: 245
- `ISC`: 14
- `Apache-2.0`: 13
- `BSD-2-Clause`: 6
- `BSD-3-Clause`: 2
- `0BSD`: 1
- `CC-BY-4.0`: 1 (`caniuse-lite` data license)
- `Python-2.0`: 1 (`argparse` package on npm)

Notes:

- This count includes platform-specific optional packages recorded in the lockfile (for example Rollup/esbuild binaries for multiple OS/CPU targets).

## Backend (Local `.venv`) License Distribution

Source: installed package metadata from `app/.venv`

- `UNKNOWN` metadata: 14
- `License :: OSI Approved :: MIT License`: 10
- `MIT`: 8
- `License :: OSI Approved :: BSD License`: 5
- `BSD-3-Clause`: 3
- plus other single-entry permissive/mixed licenses (see TSV)

Important scope note:

- This is a scan of the local virtual environment, not just the packages declared in `app/requirements.txt`.
- Local virtualenvs can contain leftover or tooling-only packages that are not part of the intended runtime release.

## Direct Backend Requirements (from `app/requirements.txt`)

Resolved against installed metadata in `app/.venv`:

- `fastapi` (`0.111.0`) -> `MIT` (classifier form)
- `uvicorn` (`0.30.0`) -> `BSD` (classifier form)
- `pydantic` (`2.7.4`) -> `MIT` (classifier form)
- `python-multipart` (`0.0.9`) -> `Apache Software License` (classifier form)
- `pdfplumber` (`0.11.8`) -> `MIT` (classifier form)
- `pypdfium2` (`4.30.0`) -> `(Apache-2.0 OR BSD-3-Clause) AND LicenseRef-PdfiumThirdParty`
- `reportlab` (`4.4.10`) -> `BSD license` (metadata text)
- `Pillow` (`10.3.0`) -> `HPND`
- `openpyxl` (`3.1.5`) -> `MIT`

## Findings / Risks

1. Local `.venv` stale AGPL PDF packages were removed and inventory was regenerated

- Legacy AGPL PDF packages were previously present in `app/.venv` from an older environment.
- They are not declared in current `app/requirements.txt`, and the backend inventory has been regenerated without them.
- Code search still shows no `PyMuPDF`/`fitz` usage in `app/app/` sources.

2. Missing repository-level license file

- If this project will be shared or distributed, add a root `LICENSE` file for the application code and a short third-party notices policy.

3. Font licensing notice not bundled

- `app/app/resources/fonts/NotoSans-Regular.ttf` is present, but no accompanying font license text was found in that directory.
- Add the font license notice file (commonly `OFL.txt` for Noto fonts) to simplify redistribution compliance.

4. `UNKNOWN` metadata does not always mean unknown legal terms

- Several Python packages omit a normalized `License` field in metadata.
- For release/commercial distribution, verify these packages against upstream `LICENSE` files and record them in a NOTICE/THIRD_PARTY_LICENSES document.

## Recommended Follow-up

1. Add a root `LICENSE` file for this repository.
2. Add bundled third-party notices (or a generated `THIRD_PARTY_LICENSES.md`) for shipped dependencies and fonts.
3. For release packaging, generate license inventories from a clean CI environment (not a long-lived local `.venv`).
