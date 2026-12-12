from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def check(*args):
    return subprocess.run([sys.executable, "-B", ROOT / "scripts/check-contrast.py", *args],
                          capture_output=True, text=True)


class Contrast(unittest.TestCase):
    def test_matrix(self):
        result = check()
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout[-100:])
        for theme in ("dark", "light"):
            for surface in ("canvas", "surface", "elevated"):
                for token in ("text-primary", "text-muted", "accent-primary",
                              "accent-secondary", "status-ok", "status-warn", "status-err"):
                    self.assertIn(f"{theme}/{token} on {surface}:", result.stdout)
                for variant in ("primary", "secondary", "ghost", "danger"):
                    for state in ("", "-hover"):
                        self.assertIn(f"{theme}/button-{variant}{state} on {surface}:", result.stdout)
        self.assertEqual(result.stdout.count("pass "), 150)
        self.assertIn("0 failure(s)", result.stdout)

    def test_light_palette_margin(self):
        output = check().stdout.splitlines()
        for label in ("accent-primary", "status-ok", "status-warn", "status-err",
                      "button-primary", "button-primary-hover", "button-danger-hover"):
            for surface in ("canvas", "surface", "elevated"):
                prefix = f"pass light/{label} on {surface}: "
                matches = [line for line in output if line.startswith(prefix)]
                self.assertEqual(len(matches), 1, prefix)
                self.assertGreaterEqual(float(matches[0][len(prefix):].split(":")[0]), 4.70)

    def test_original_palette(self):
        original = subprocess.run(["git", "show", "71673bf^:tokens.json"], cwd=ROOT,
                                  capture_output=True)
        if original.returncode:
            self.skipTest("original muted tokens require history before 71673bf")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "tokens.json"
            source.write_bytes(original.stdout)
            result = check(source)
            self.assertEqual(result.returncode, 1)
            self.assertIn("FAIL light/button-primary on canvas: 3.55:1 (need 4.5)", result.stdout)
            self.assertIn("pass light/ui-accent-primary on canvas: 3.55:1 (need 3.0)", result.stdout)
            self.assertIn("pass light/badge-err on canvas: 9.22:1", result.stdout)
            self.assertIn("FAIL light/text-muted on canvas: 4.37", result.stdout)
            self.assertIn("FAIL light/text-muted on elevated: 4.06", result.stdout)

    def test_badges(self):
        output = check().stdout
        for theme in ("dark", "light"):
            for surface in ("canvas", "surface", "elevated"):
                for tone in ("neutral", "accent", "ok", "warn", "err"):
                    self.assertIn(f"pass {theme}/badge-{tone} on {surface}:", output)
        self.assertIn("pass dark/badge-ok on elevated: 6.80:1", output)
        self.assertIn("pass light/badge-err on canvas: 9.18:1", output)
