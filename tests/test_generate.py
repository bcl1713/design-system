import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ("tokens.json", "docs/print-tokens-dark.css", "docs/print-tokens-light.css",
           "graphics/svg-palette.svg", "docs/nocturne.typ", "graphics/mermaid-theme.json")


class Mirrors(unittest.TestCase):
    def test_clean_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            for name in ("scripts/generate.py", "web/theme.css", "docs/nocturne.typ.in"):
                target = checkout / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            subprocess.run([sys.executable, "-B", checkout / "scripts/generate.py"],
                           check=True, capture_output=True)
            for name in OUTPUTS:
                self.assertEqual((checkout / name).read_bytes(), (ROOT / name).read_bytes(), name)

    def test_typst_light_mapping(self):
        light = json.loads((ROOT / "tokens.json").read_text())["themes"]["light"]
        brief = (ROOT / "docs/nocturne.typ").read_text()
        self.assertIn("#let nocturne-brief(", brief)
        self.assertNotIn("{{", brief)
        colors = re.findall(r'rgb\("([^"]+)"\)', brief)
        self.assertEqual(colors, [light[key] for key in (
            "text-primary", "border-subtle", "accent-primary", "text-muted",
            "accent-primary", "border-subtle", "text-muted", "text-muted")])

    def test_mermaid_themes(self):
        tokens = json.loads((ROOT / "tokens.json").read_text())
        config = json.loads((ROOT / "graphics/mermaid-theme.json").read_text())
        for name, theme in tokens["themes"].items():
            self.assertEqual(config[name]["theme"], "base")
            variables = config[name]["themeVariables"]
            self.assertEqual(variables["lineColor"], theme["text-muted"])
            self.assertEqual(variables["errorTextColor"], theme["status-err"])
            self.assertEqual(variables["fontFamily"], ", ".join(tokens["typography"]["sans"]))
            self.assertEqual(len(variables), 12)
