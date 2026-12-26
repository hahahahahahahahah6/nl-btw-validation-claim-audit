# Dutch BTW claim auditor

This static auditor compares documentation claims with Python source evidence without executing the source. It ignores fenced Markdown blocks. Subjects include Dutch VAT, Netherlands VAT, btw-identificatienummer, btw-nummer, BTW and nl.btw. A bare VAT number alone is not a subject.

Evidence consists only of calls to these functions, including imported aliases:

```python
stdnum.nl.btw.validate
stdnum.nl.btw.is_valid
```

Calls to `compact` and to other modules do not count. Finding IDs:

```text
documented-nl-btw-validation-claim-false
documented-no-nl-btw-validation-claim-false
```

Install with `python3 -m pip install .`, then run:

```sh
nl-btw-validation-claim-audit audit PATH --json --verbose
```

Findings return exit status 1; clean audits return 0, and usage or I/O errors return 2. Use `--ignore ID` to suppress a finding and `--version` to display the version. Evidence confined to tests yields medium severity for a contradicted denial; production evidence yields high severity.

Runtime uses only the Python standard library and requires Python 3.9 or newer. Run tests with `python3 -m unittest discover -s tests`; optional live checks require python-stdnum 2.2.
