# Camera

Personal CLI that reads a hand-maintained photography log (Excel spreadsheet: one row per frame, with camera, lens, exposure and GPS data) and produces EXIF metadata for the scanned/exported JPEGs. It exists so the owner doesn't have to pay for a commercial tool. Single-user hobby project; the GitHub repo is public.

## Layout

- `src/cleopatra/cli.py`: a `click` group `main` with one command, `sync`. It reads the spreadsheet with polars (`read_excel`, fastexcel backend), derives the combined date/time and the `BBBBSSSS.JPG` file name from Batch + Seq (`_derive`), then writes EXIF into each matching JPEG in `--directory`. `--dry-run` reports without writing; missing files are skipped and reported.
- `src/cleopatra/exif.py`: pure derivation (`build_exif`, `to_dms`, `to_rational`, `to_lens_specification`) plus `write_exif`, which merges over the file's existing EXIF with `piexif` and rewrites it in place without re-encoding the image.
- `tests/`: pytest unit tests on invented data (`test_exif.py`), plus synthetic JPEGs made at test time.
- `pyproject.toml` / `pdm.lock`: PDM project, `requires-python >=3.14`, `distribution = false`. Script alias `cli` is defined under `[tool.pdm.scripts]`.
- No CI. `README.md` is a heading and one line.

## Environment

- Runs on the owner's WSL2 machine only. Shell scripts should be zsh.
- Python 3.14 in a local `.venv` (gitignored); deps managed by PDM.
- `exiftool` is no longer used by the project.

## Commands

Verified:
- `.venv/bin/python -m pytest -q` runs the suite.
- `.venv/bin/python -c "import sys; sys.path.insert(0,'.'); from src.cleopatra.cli import main; main(['sync','--help'])"` works and prints help.
- `pdm --version` works (2.29.7).

Unverified (not run):
- `pdm run cli sync -s <file.xlsx>`: the documented script alias; the `src.cleopatra.cli:main` path in pyproject looks odd, check it before relying on it. The same `sync` was verified through the `python -c` form above, with `-d <dir>` and `--dry-run`, on a synthetic workbook.
- Lint: none exists.

## Spreadsheet format (inferred from the code, no sample in the repo)

Columns: Date, Time, F Number, Exposure Time, Focal Length, GPS Latitude, GPS Longitude, GPS Altitude, Lens Make, Lens Model, Lens Info, ISO, Time Zone, Batch, Seq, Notes. `--model` and `--make` default to a film camera; they apply to every row. Never commit real photo logs or location data; use small synthetic fixtures for tests.

## Long-term vision (far off)

An iOS app for use while shooting on a film camera (the owner's Nikon F2). At the moment of each frame the owner taps to snap the parameters on the spot (the phone supplies time, time zone and GPS; the owner enters aperture, shutter speed, ISO, lens) and saves them. At home they export the log, then apply it to the developed, scanned photos. This CLI is the "apply" half and today stands in for the whole pipeline, with a hand-maintained spreadsheet as the interchange format. We are a long way from the app; don't start building it unprompted. Do keep the spreadsheet schema and the pure derivation logic in the CLI stable and well-defined, since an app export would likely have to feed it.

## Direction (near term)

- EXIF is now written from Python with `piexif` (pure Python, no re-encode; chosen over `pyexiv2`, which wraps C++ exiv2). It is unmaintained since 2019, so the version is pinned `<1.2` and the unit tests are the safety net.
- Intentional differences from the old exiftool command: no XMP `DateTime` (exiftool filed `-DateTime` under XMP by accident), EXIF dates carry no zone suffix (the zone lives in `OffsetTime*`, as exiftool already did), and a negative altitude sets `GPSAltitudeRef=1` instead of always 0.
- Still open: a `--batch` filter option (the old hardcoded filter is gone) and the odd batch zero-pad width (8) vs. file-name scheme.

## Conventions

- **Camera vs. Cleopatra.** `Camera` is the product: repository, folder, docs, UI title, environment variables, `~/.config/camera`. `Cleopatra` is the codename: namespaces, packages, cloud identities and resources.
- Existing style: 2-space indent, single-file module, polars expression pipelines, `click` decorators. This is early code, not a strict style guide; keep it consistent within a file but improve where sensible (type hints, splitting pure functions out of the click command so they can be tested).
- Keep column-derivation logic as pure functions/expressions so it can be unit tested without photos.

## Known deficiencies

- No CI; tests are local only.
- `numpy` is declared as a dependency but isn't used by the code. (The lock is back in sync since `pdm add piexif`.)
- `Notes` is read but unused.
- Hardcoded `.JPG` extension and file-name scheme. Missing target files are now skipped with a message.
- Dependencies are current (locked Sept 2026) but Python 3.14 is required, so older interpreters won't work.

## Git workflow

Single `master` branch, merged via PRs (history shows "Add sync script (#1)"). Work on a feature branch and open a PR; don't merge without the owner saying so. Don't commit `.venv`, `.pdm-python`, or `__pycache__` (already gitignored).
