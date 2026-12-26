import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nl_btw_validation_claim_audit.audit import NEGATIVE_ID, POSITIVE_ID, audit_path, main

ROOT = Path(__file__).resolve().parents[1]

def write(root, name, text):
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

class AuditTests(unittest.TestCase):
    def test_self_audit(self):
        self.assertEqual(audit_path(ROOT)[0], [])

    def test_subjects_and_fences(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Validates VAT number.\nValidates Dutch VAT number.\nValidates Netherlands VAT.\nValidates btw-identificatienummer.\nValidates btw-nummer.\nValidates BTW.\nValidates nl.btw.\nValidates stdnum.nl.btw.\n```\nValidates BTW\n```\n')
            findings, _ = audit_path(tmp)
            self.assertEqual([f['line'] for f in findings], [2, 3, 4, 5, 6, 7, 8])
            self.assertTrue(all(f['id'] == POSITIVE_ID for f in findings))

    def test_evidence_calls_and_severity(self):
        examples = ['from stdnum.nl import btw\nbtw.validate("x")', 'import stdnum.nl.btw as v\nv.is_valid("x")', 'from stdnum.nl.btw import validate as check\ncheck("x")', 'from stdnum import nl as m\nm.btw.validate("x")', 'import stdnum.nl.btw\nstdnum.nl.btw.is_valid("x")']
        for source in examples:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'No Dutch VAT validation is provided.\n')
                write(tmp, 'tests/test_x.py', source)
                findings, _ = audit_path(tmp)
                self.assertEqual([(f['id'], f['severity']) for f in findings], [(NEGATIVE_ID, 'medium')])
                write(tmp, 'app.py', source)
                self.assertEqual(audit_path(tmp)[0][0]['severity'], 'high')

    def test_non_evidence(self):
        sources = ['from stdnum.nl.btw import validate', 'from stdnum.nl import btw\nbtw.compact("x")', 'def validate_nl_btw(x): return True']
        sources += [f'from stdnum.{module} import validate\nvalidate("x")' for module in ('nl.bsn', 'nl.brin', 'mz.nuit', 'luhn')]
        for source in sources:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'Validates Dutch VAT numbers.\n')
                write(tmp, 'app.py', source)
                self.assertEqual([f['id'] for f in audit_path(tmp)[0]], [POSITIVE_ID])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Dutch VAT validation is supported.\n')
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(['audit', tmp, '--json', '--verbose']), 1)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload['findings'][0]['id'], POSITIVE_ID)
            self.assertIn('scanned', payload)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(['audit', tmp, '--ignore', POSITIVE_ID]), 0)
                with self.assertRaises(SystemExit) as ctx:
                    main(['--version'])
                self.assertEqual(ctx.exception.code, 0)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(['audit', str(Path(tmp) / 'missing')]), 2)
                self.assertEqual(main([]), 2)

class StdnumFactsTests(unittest.TestCase):
    def test_live_facts(self):
        try:
            from stdnum.nl import btw
            from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidLength
        except ImportError:
            self.skipTest('python-stdnum not installed')
        for name in ('compact', 'validate', 'is_valid'):
            self.assertTrue(hasattr(btw, name), name)
        for name in ('format', 'checksum', 'calc_check_digit', 'calc_check_digits', 'info', 'split', 'mask', 'get_type', 'convert', 'to_vat', 'to_bsn'):
            self.assertFalse(hasattr(btw, name), name)
        for value, expected in [('004495445B01', '004495445B01'), ('NL4495445B01', '004495445B01'), ('NL002455799B11', '002455799B11')]:
            self.assertEqual(btw.validate(value), expected)
            self.assertTrue(btw.is_valid(value))
        for value, expected in [('  nl 004-495.445b01  ', '004495445B01'), ('', '000000000'), ('abc', '000000000ABC'), ('００４４９５４４５Ｂ０１', '004495445Ｂ01'), ('004495445_B01', '004495445_B01')]:
            self.assertEqual(btw.compact(value), expected)
        with self.assertRaises(InvalidChecksum):
            btw.validate('123456789B90')
        for value in ('004495445B00', '000000000B01', '004495445C01', '', 'abc', '004495445B1', '004495445_B01', '004495445B01NL'):
            with self.subTest(value=value), self.assertRaises(InvalidFormat):
                btw.validate(value)
            self.assertFalse(btw.is_valid(value))
        with self.assertRaises(InvalidLength):
            btw.validate('004495445B011')

if __name__ == '__main__':
    unittest.main()
