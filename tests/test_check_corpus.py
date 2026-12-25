"""tools/check_corpus.py: exit 0 when store db, manifest and objects agree; exit 1 naming every drift."""

import io
import json
import pathlib
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from tools import check_corpus as cc
from tests.test_store import PNG, asset, seed
from adapters.store.sqlite_store import SqliteStore


class Gate(unittest.TestCase):
    def test_clean_store_exits_zero(self):
        with tempfile.TemporaryDirectory() as d:
            s = SqliteStore(pathlib.Path(d)); seed(s); s.put(asset(), PNG); s.close()
            out = io.StringIO()
            with redirect_stdout(out):
                rc = cc.main(["--store", d])
        self.assertEqual(rc, 0)
        self.assertIn("1 assets", out.getvalue())

    def test_drift_exits_one_and_prints_each_problem(self):
        with tempfile.TemporaryDirectory() as d:
            s = SqliteStore(pathlib.Path(d)); seed(s); s.put(asset(), PNG); s.close()
            with (pathlib.Path(d) / "MANIFEST.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"sha256": "f" * 64}) + "\n")
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                rc = cc.main(["--store", d])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", err.getvalue())

    def test_missing_store_is_a_loud_failure_not_a_pass(self):
        with tempfile.TemporaryDirectory() as d:
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                rc = cc.main(["--store", str(pathlib.Path(d) / "nope")])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
