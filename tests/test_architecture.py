"""The decoupling rules, enforced: core/ imports nothing from adapters and never PIL; PIL only in adapters/image."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMPORT = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", re.M)


def imports_of(path: pathlib.Path) -> set[str]:
    return {m.group(1) for m in IMPORT.finditer(path.read_text(encoding="utf-8"))}


def py_files(*parts: str) -> list[pathlib.Path]:
    d = ROOT.joinpath(*parts)
    return sorted(d.rglob("*.py")) if d.exists() else []


class Decoupling(unittest.TestCase):
    def test_core_is_pure(self):
        for f in py_files("core"):
            names = imports_of(f)
            self.assertFalse({n for n in names if n.split(".")[0] in ("adapters", "cli", "tools")}, f)
            self.assertFalse({n for n in names if n.split(".")[0] in ("PIL", "http", "socket", "sqlite3", "subprocess") or n in ("urllib.request", "urllib.robotparser")},
                             f"{f.name} does I/O or imports PIL")

    def test_pil_only_inside_adapters_image(self):
        for parts in (("core",), ("adapters", "sources"), ("adapters", "store"), ("adapters", "export"), ("tools",)):
            for f in py_files(*parts):
                self.assertFalse({n for n in imports_of(f) if n.split(".")[0] == "PIL"}, f)
        cli = ROOT / "cli.py"
        if cli.exists():
            self.assertFalse({n for n in imports_of(cli) if n.split(".")[0] == "PIL"})

    def test_adapters_depend_on_core_ports_not_on_each_other(self):
        for group in ("sources", "store", "export", "image"):
            for f in py_files("adapters", group):
                for n in imports_of(f):
                    top = n.split(".")
                    if top[0] == "adapters" and len(top) > 1:
                        self.assertEqual(top[1], group, f"{f} imports another adapter group: {n}")

    def test_tests_never_touch_the_network(self):
        banned = {"urllib.request", "http.client", "socket"}
        for f in py_files("tests"):
            self.assertFalse(imports_of(f) & banned, f"{f.name} imports a network module; use fixtures")


if __name__ == "__main__":
    unittest.main()
