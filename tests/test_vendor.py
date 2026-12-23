import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Vendor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plain = self.root / "plain app/app/static/nocturne-tokens.css"
        self.plain.parent.mkdir(parents=True)
        self.app = self.root / "mission"
        self.svgs = [self.app / path for path in ("public/vite.svg", "src/assets/react.svg")]
        for svg in self.svgs:
            svg.parent.mkdir(parents=True)
            svg.write_text('<svg><style data-nocturne="generated">old</style><path/></svg>')
        (self.app / "src/theme").mkdir()
        self.manifest = self.root / "repos"
        self.manifest.write_text("# test\nvendor:plain plain app\nvendor:mission mission\n")

    def propagate(self, *args, env=None):
        return subprocess.run(["bash", ROOT / "scripts/propagate.sh", *args,
                               "--manifest", self.manifest], cwd=self.root, env=env,
                              capture_output=True, text=True)

    def graph_fixture(self):
        self.manifest.write_text("vendor:workmap mission\nvendor:backstory plain app\n")
        graph = self.root / "plain app/static/src/nocturne-graph.css"
        graph.parent.mkdir(parents=True)
        self.assertEqual(self.propagate().returncode, 0)
        source = graph.with_name("graph.css")
        source.write_text('@import "./nocturne-graph.css";\n.panel { color: red }\n'
                          '@media (forced-colors: none) { .graph-map[data-renderer=webgl] '
                          '{ background-image: var(--graph-background) } }\n')
        bundle = graph.parents[1] / "graph.css"
        header, rule = graph.read_text().split(".graph-map {")
        fresh = (".graph-map{" + rule.strip().replace(";\n}", "}") +
                 ".panel{color:red}@media(forced-colors:none){.graph-map[data-renderer=webgl]"
                 "{background-image:var(--graph-background)}}\n" + header)
        bundle.write_text(fresh)
        # Replay two compiler outputs without requiring a system esbuild for unit tests.
        builder = self.root / "trusted esbuild"
        builder.write_text(f"""#!/usr/bin/env python3
import sys
from pathlib import Path
if sys.argv[1:] == ["--version"]:
    print("0.28.2")
    sys.exit()
assert sorted(sys.argv[1:]) == sorted(["static/src/graph.css", "--bundle", "--format=esm",
                                     "--minify", "--log-level=info"])
css = Path("static/src/graph.css").read_text()
assert "red" in css or "blue" in css
print({fresh!r}.replace("color:red", "color:blue" if "blue" in css else "color:red"), end="")
""")
        builder.chmod(0o755)
        self.builder = builder
        return graph, source, bundle

    def graph_check(self):
        return self.propagate("--check", env=dict(os.environ, ESBUILD_BINARY_PATH=str(self.builder)))

    def test_unrelated_graph_source_drift(self):
        _, source, bundle = self.graph_fixture()
        fresh = bundle.read_bytes()
        source.write_text(source.read_text().replace("red", "blue"))
        result = self.graph_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"DRIFT {bundle}", result.stdout)
        self.assertEqual(bundle.read_bytes(), fresh)

    def test_served_graph_media_drift(self):
        _, _, bundle = self.graph_fixture()
        changed = bundle.read_bytes().replace(b"forced-colors:none", b"forced-colors:active")
        bundle.write_bytes(changed)
        result = self.graph_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"DRIFT {bundle}", result.stdout)
        self.assertEqual(bundle.read_bytes(), changed)

    def test_graph_builder_required(self):
        _, source, _ = self.graph_fixture()
        source.write_text("invalid")
        self.assertEqual(self.graph_check().returncode, 1)
        source.write_text(".panel { color: red }")
        self.builder.write_text("#!/bin/sh\necho 0.27.0\n")
        self.assertIn("0.28.2", self.graph_check().stderr)
        self.builder.unlink()
        self.assertEqual(self.graph_check().returncode, 1)

    def test_graph_rejects_downstream_builder(self):
        _, source, _ = self.graph_fixture()
        self.builder = self.builder.rename(source.parent / "esbuild")
        result = self.graph_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("refusing downstream", result.stderr)

    def test_graph_mirrors(self):
        graph, _, bundle = self.graph_fixture()
        fresh = bundle.read_text()
        bundle.write_text(fresh.replace("70%", "80%"))
        result = self.graph_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"DRIFT {bundle}", result.stdout)
        bundle.write_text(fresh)
        result = self.graph_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        digest = hashlib.sha256((ROOT / "web/theme.css").read_bytes()).hexdigest()
        for path in (graph, self.app / "nocturne.css"):
            self.assertIn(digest, path.read_text())
            path.write_text(path.read_text().replace("--graph-background", "--stale"))
        self.assertEqual(self.propagate("--check").stdout.count("DRIFT"), 2)

    def test_mixed(self):
        dep = self.root / "dep"
        dep.mkdir()
        package = dep / "package.json"
        package.write_text('{"dependencies":{"@bcl/design-system":"old"}}')
        with self.manifest.open("a") as f:
            f.write("dep\n")
        result = self.propagate("--check")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("DRIFT", result.stdout)
        self.assertIn("SKIP", result.stdout)
        self.assertFalse(self.plain.exists())
        self.assertIn("old", package.read_text())
        self.assertIn(">old<", self.svgs[0].read_text())

    def test_indented_vendor_entries_are_checked(self):
        self.manifest.write_text("  vendor:plain plain app\n\tvendor:mission mission\n")
        result = self.propagate("--check")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout.count("DRIFT"), 6)
        self.assertNotIn("SKIP", result.stdout)
        self.assertFalse(self.plain.exists())
        self.assertIn(">old<", self.svgs[0].read_text())

    def test_roundtrip(self):
        result = self.propagate()
        self.assertIn("UPDATED", result.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        digest = hashlib.sha256((ROOT / "web/theme.css").read_bytes()).hexdigest()
        plain = self.plain.read_text()
        self.assertIn(digest, plain)
        self.assertIn("--font-sans", plain)
        self.assertNotIn("@import", plain)
        css = (self.app / "public/nocturne.generated.css").read_text()
        self.assertEqual(css, (self.app / "src/theme/nocturne.generated.css").read_text())
        for svg in self.svgs:
            self.assertIn(css + "</style><path/>", svg.read_text())
        data = json.loads((self.app / "src/theme/nocturne.generated.json").read_text())
        self.assertEqual(data["sha256"], digest)
        tokens = json.loads((ROOT / "tokens.json").read_text())
        self.assertEqual(data["themes"]["light"]["--text-muted"], tokens["themes"]["light"]["text-muted"])
        for args in (("--check",), ()):
            result = self.propagate(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.count("UNCHANGED"), 6)
        self.plain.write_text(plain + "/* stale */")
        self.assertEqual(self.propagate("--check").returncode, 1)
        self.assertTrue(self.plain.read_text().endswith("/* stale */"))

    def test_invalid_targets(self):
        self.svgs[1].write_text("<svg/>")
        self.plain.symlink_to(self.manifest)
        result = self.propagate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("2 failed", result.stdout)
        self.assertFalse((self.app / "public/nocturne.generated.css").exists())
        self.assertTrue(self.manifest.read_text().startswith("# test"))

    def test_misplaced_check(self):
        result = subprocess.run(["bash", ROOT / "scripts/propagate.sh",
                                 "vendor:plain plain app", "--check"],
                                cwd=self.root, capture_output=True, text=True)
        self.assertFalse(self.plain.exists())
        self.assertEqual(result.returncode, 2)

    def test_previous_mirrors(self):
        self.plain.write_text("/* Generated by scripts/vendor-nocturne.py; DO NOT EDIT.\n"
                              " * Source commit: old\n * Source theme.css SHA256: old\n */\n")
        data = self.app / "src/theme/nocturne.generated.json"
        data.write_text('{"generatedBy":"scripts/vendor-nocturne.py","sha256":"old"}')
        result = self.propagate()
        self.assertEqual(result.returncode, 0, result.stderr)
        digest = hashlib.sha256((ROOT / "web/theme.css").read_bytes()).hexdigest()
        self.assertIn(digest, self.plain.read_text())
        self.assertEqual(json.loads(data.read_text())["sha256"], digest)

    def test_manifest_must_be_file(self):
        result = subprocess.run(["bash", ROOT / "scripts/propagate.sh", "--check",
                                 "--manifest", self.root], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("regular file", result.stderr)

    def test_invalid_manifest_arguments_never_dispatch(self):
        # Keep even an unintended default-manifest fallback inside this fixture.
        source = self.root / "source"
        (source / "scripts").mkdir(parents=True)
        script = source / "scripts/propagate.sh"
        shutil.copyfile(ROOT / "scripts/propagate.sh", script)
        marker = self.root / "dispatched"
        (source / "scripts/vendor-nocturne.py").write_text(
            'from pathlib import Path\nPath("dispatched").touch()\n')
        for manifest in (source / ".design-system-repos", self.root / "--check"):
            manifest.write_text("vendor:plain plain app\n")
        for args in (("--manifest", ""), ("--manifest", "--check"),
                     ("--manifest", self.manifest, "--check")):
            with self.subTest(args=args):
                marker.unlink(missing_ok=True)
                result = subprocess.run(["bash", script, *args], cwd=self.root,
                                        capture_output=True)
                self.assertFalse(marker.exists())
                self.assertEqual(result.returncode, 2)

    def test_explicit_dash_filename_in_check_mode(self):
        (self.root / "--check").write_text("vendor:plain plain app\n")
        result = subprocess.run(["bash", ROOT / "scripts/propagate.sh", "--check",
                                 "--manifest", "./--check"], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("DRIFT", result.stdout)
        self.assertFalse(self.plain.exists())

    def test_unrecognized_css(self):
        self.plain.write_text("/* local */")
        result = self.propagate()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.plain.read_text(), "/* local */")

    def test_stale_tokens(self):
        import sys

        source = self.root / "source"
        (source / "scripts").mkdir(parents=True)
        (source / "web").mkdir()
        for name in ("scripts/generate.py", "scripts/vendor-nocturne.py", "web/theme.css"):
            shutil.copyfile(ROOT / name, source / name)
        (source / "tokens.json").write_text("{}")
        result = subprocess.run([sys.executable, "-B", source / "scripts/vendor-nocturne.py",
                                 "plain", self.root / "plain app"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("stale tokens.json", result.stderr)
        self.assertFalse(self.plain.exists())
