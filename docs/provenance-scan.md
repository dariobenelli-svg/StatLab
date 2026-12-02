# Provenance scan of the StatLab repository

This report documents a check for third-party code, licences and copyright notices in the StatLab
repository. It is kept here for users and reviewers, and can be reproduced by anyone (see the end of the page).

## Summary

- **No third-party licence headers or copyright notices** were found in StatLab's source code
  (Python modules, tests, launch scripts, workflow files).
- All licence and copyright detections are expected: the AGPL v3 licence of StatLab itself, the standard
  copyright line of the Free Software Foundation in the official licence text, the author's copyright
  notice, and the README's description of third-party test data that is **not** included in the repository.
- No e-mail addresses were found; all URLs point to StatLab's own pages, to the sources of the reference
  datasets, or to documentation.

## Scope and method

| Item | Value |
|---|---|
| Date | 2 December 2026 |
| Repository state | branch `main` on 2 December 2026 (version 0.9.0 plus the unreleased changes listed in `CHANGELOG.md`) |
| Files | the 106 files tracked by Git (files excluded by `.gitignore`, such as personal sessions and local environments, are not part of the repository) |
| Tool | [ScanCode Toolkit](https://github.com/aboutcode-org/scancode-toolkit) 33.0.0, SPDX licence list 3.28 |
| Options | licences with matched text, copyrights, holders and authors, e-mails, URLs, file information (`scancode -clieu --license-text`) |
| Files scanned | 105 (`.gitignore` is skipped by ScanCode by default) |
| Scan errors | none |

The files comprise 19 Python modules, 30 Markdown documents (user guide, README and other documentation),
34 NIST reference data files, 7 CSV files with public R datasets, 6 launch scripts, and configuration,
translation and metadata files.

## Results

### Licence detections

| SPDX expression reported | File | Interpretation |
|---|---|---|
| `AGPL-3.0-only` | `LICENSE` | Official, unmodified text of the GNU Affero General Public License v3, StatLab's licence |
| `AGPL-3.0-only` | `CITATION.cff` | Licence field of the citation metadata |
| `AGPL-3.0-only` | `CONTRIBUTING.md` | Statement that StatLab is released under the AGPL v3 |
| `LicenseRef-scancode-unknown-license-reference` | `CONTRIBUTING.md` | The sentence "you agree that it will be distributed under the same license", which refers to the AGPL v3 |
| `AGPL-3.0-only AND LicenseRef-scancode-warranty-disclaimer` | `README.md` | StatLab's licence notice and the standard AGPL warranty disclaimer |
| `AGPL-3.0-only AND LicenseRef-scancode-proprietary-license` | `README.md` | The licence badge at the top of the README; the "proprietary" part is a false positive triggered by the badge markup |
| `LicenseRef-scancode-proprietary-license` | `README.md` | The paragraph explaining that the Babraham course data are distributed under a non-commercial licence and are therefore **not** included in the repository (they are downloaded at test time) |

No licence was detected in any `.py`, `.sh`, `.command`, `.bat`, `.yml`, `.toml`, `.json`, `.csv`
or `.dat` file.

### Copyright notices

| Holder | File | Interpretation |
|---|---|---|
| Free Software Foundation, Inc. | `LICENSE` | The copyright line of the licence text itself, which is part of the official text |
| Dario Benelli | `README.md` | StatLab's copyright notice |

No other copyright holders and no authors were detected.

### Third-party material included in the repository

These files are not StatLab's own work; their origin is stated in the README:

- `tests/nist/`: NIST Statistical Reference Datasets, a work of the U.S. Government.
- `tests/dati_pubblici/`: datasets distributed with R (packages `datasets` and `survival`).
- `LICENSE`: the official text of the GNU AGPL v3.

The Babraham Institute course data used in `tests/test_prism.py` are not redistributed: the test
downloads them at run time.

## Limitations

ScanCode recognises licence texts, licence references and copyright statements. A fragment of code copied
**without** its licence header or copyright notice would not be detected by this method. To cover that case,
a snippet-matching scan against a database of open-source code (SCANOSS) is included in the `provenance`
workflow of this repository; at the date of this report it could not be completed (see below).

Short, generic statements that any programmer would write in the same way (reading a file, formatting a
number, calling a library function) can resemble existing code without being copied and are not protected
by copyright; statistical methods are implemented from their published descriptions, and the computations
rely on established libraries (NumPy, SciPy, pandas, statsmodels, matplotlib) used as dependencies under
their own licences, not copied into the repository.

## Snippet matching (SCANOSS)

A snippet-matching scan with [SCANOSS](https://www.scanoss.com) (scanoss-py 1.54.3, which queries the
free OSSKB knowledge base at `api.osskb.org`) was attempted on 2 December 2026, on the same set of tracked
files:

- from GitHub Actions, through the `provenance` workflow: the service answered "OSSKB is at capacity"
  (HTTP 504) and, on a second run, "Rate limit exceeded" (HTTP 503) for the shared GitHub runners;
- from the author's own computer: the service again answered "OSSKB is at capacity" (HTTP 504) for every
  request.

No result was therefore obtained, and **this report makes no claim based on snippet matching**. The
`provenance` workflow is kept in the repository so that the scan can be repeated by anyone when the
service is available; this section will be updated with its results.

## How to reproduce

Locally, from the repository folder:

```bash
pip install scancode-toolkit scanoss
scancode -clieu --license-text --json-pp scancode.json .
scanoss-py scan . -o scanoss.json
```

On GitHub: **Actions › provenance › Run workflow**. The summary appears on the page of the run, and the full
JSON reports are attached to it as artifacts.
