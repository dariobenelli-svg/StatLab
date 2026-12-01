# Contributing to StatLab

Thank you for your interest in StatLab. Contributions of every size are welcome: bug reports,
numerical checks against other software, translations, documentation and code.

## Reporting a bug

Open an [issue](../../issues) and include:

- what you did (section, experimental design, options selected);
- what you expected and what you got;
- your operating system and Python version;
- if possible, the data (a small table pasted into the issue or a `.statlab` project file).

**Numerical discrepancies are the most valuable reports.** If StatLab gives a different result from
R, Prism, SPSS or a textbook, please include the data, the other program's name and version, and its
exact output. A discrepancy is not always an error (for example, exact versus approximate P values,
or different conventions for ties), but every one deserves an explanation.

## Suggesting a feature

Open an issue describing the experiment and the analysis you need, ideally with a reference
(a textbook chapter, a paper, or the documentation of another program). Analyses commonly used in
experimental biology have priority.

## Contributing code

1. Fork the repository and create a branch for your change.
2. Install the development dependencies:

   ```bash
   pip install -r requirements-test.txt
   ```

3. Make your change and add tests in the `tests` folder.
4. Run the full test suite and make sure it passes:

   ```bash
   python -m pytest tests -q
   ```

5. Open a pull request describing what you changed and why.

### Rules for statistical code

- Every new statistical method needs a test that compares StatLab with an **independent reference**:
  a published result, certified values (e.g. NIST), or the output of established software
  (R, scipy, statsmodels, pingouin). Record the reference and its version in a comment.
- Keep statistical computations in `stats_core.py` and their plain-language reading in `interpret.py`;
  `app.py` handles the interface only.
- When a method has more than one accepted convention, follow the one used by GraphPad Prism where
  possible, and state it in the results table or in the interpretation.

### Code organization

| File | Content |
|---|---|
| `app.py` | Streamlit interface |
| `stats_core.py` | Statistical tests and models |
| `interpret.py` | Plain-language interpretation of results |
| `plots.py` | Graphs and multi-panel figures |
| `project.py` | Saving and opening projects |
| `i18n.py`, `lingue/` | Interface languages |
| `tests/` | Automated tests and reference data |

Many identifiers and comments are in Italian, the author's language. New code may be written in
English.

## Translations

User-facing strings are written in Italian in the source code and act as keys; their translations
are stored in `lingue/<language code>.json` (currently `en.json`). To add or correct a translation,
edit the JSON file. Placeholders such as `{n}` or `{g1}` must be kept unchanged; the test
`tests/test_lingue.py` checks this automatically.

## License of contributions

StatLab is released under the GNU Affero General Public License v3. By submitting a contribution,
you agree that it will be distributed under the same license.

## Code of conduct

Please be respectful and constructive. Discussions are about the work, not about people.
