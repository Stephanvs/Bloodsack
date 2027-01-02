"""Small failure-path checks for the CI gate, with no compiler or network needed."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


source_guards = module("source_guards", ".github/scripts/check_sources.py")
coverage = module("coverage", "docs/design/test_coverage.py")
installer = module("installer", ".github/scripts/install_blood.py")
slang = module("slang_installer", ".github/scripts/install_slang.py")
layer_state = module("layer_state", "docs/design/layer_state.py")
windows_tools = module("windows_tools", ".github/scripts/windows_tools.py")
windows_vulkan = module("windows_vulkan", ".github/scripts/windows_vulkan.py")


class GateTests(unittest.TestCase):
    def test_merge_marker_and_missing_game_replay_are_named(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'engine').mkdir();(root/'examples/game').mkdir(parents=True)
            (root/'engine/broken.blood').write_text('<<<<<<< ours\nnamespace broken\n',encoding='utf-8')
            (root/'examples/game/package.blood').write_text('Package {}',encoding='utf-8')
            (root/'examples/game/game.blood').write_text('impl sack.Game for Game {}',encoding='utf-8')
            wrong=source_guards.problems(root)
            self.assertTrue(any('engine/broken.blood: unresolved merge marker' in x for x in wrong))
            self.assertTrue(any('examples/game: game needs' in x for x in wrong))
            (root/'engine/broken.blood').write_text('namespace broken\n',encoding='utf-8')
            (root/'examples/game/game_tests.blood').write_text('test "replays" { sack.try_game<Game>() }',encoding='utf-8')
            self.assertEqual(source_guards.problems(root),[])

    def test_archive_query_is_not_part_of_the_cached_filename(self):
        data = b"verified runtime archive fixture"
        expected = hashlib.sha256(data).hexdigest()
        def fetched(args, **kwargs):
            Path(args[args.index("--output") + 1]).write_bytes(data)
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(windows_vulkan, "find_tool", return_value="curl.exe"), patch.object(windows_vulkan.subprocess, "run", side_effect=fetched) as fetch, contextlib.redirect_stdout(io.StringIO()):
                path = windows_vulkan.download("https://github.com/KhronosGroup/Vulkan-Loader/archive/example.tar.gz?cache=test", expected, Path(folder))
            self.assertEqual(path.name, "example.tar.gz")
            self.assertEqual(path.read_bytes(), data)
            self.assertIn("?cache=test", fetch.call_args.args[0][-1])
            self.assertNotIn("--user-agent", fetch.call_args.args[0])
            self.assertNotIn("-A", fetch.call_args.args[0])
            path.write_bytes(b"corrupt cached archive")
            with self.assertRaisesRegex(SystemExit, "SHA-256 mismatch"):
                windows_vulkan.download("https://github.com/KhronosGroup/Vulkan-Loader/archive/example.tar.gz?cache=test", expected, Path(folder))

    def test_windows_tool_exports_preserve_drive_letters_and_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "runner env.txt"
            with patch.dict(os.environ, {"GITHUB_ENV": str(target)}), patch.object(windows_tools, "find_tool", side_effect=lambda name: f"D:\\a\\Proof tools\\{name}.exe"), patch.object(windows_tools.subprocess, "check_output", return_value="Tool version\n") as run, contextlib.redirect_stdout(io.StringIO()):
                windows_tools.main()
            self.assertIn("BLOOD_CC=D:\\a\\Proof tools\\clang.exe\n", target.read_text())
            self.assertEqual(run.call_args_list[1].args[0], ["D:\\a\\Proof tools\\lld-link.exe", "--version"])

    def test_missing_windows_tool_has_a_named_failure(self):
        with patch.dict(os.environ, {name: "" for name in windows_tools.ENV.values()}), patch.object(windows_tools.shutil, "which", return_value=None), patch.object(windows_tools.Path, "is_file", return_value=False):
            with self.assertRaisesRegex(SystemExit, "7z: not found"):
                windows_tools.find_tool("7z")

    def test_loader_audit_rejects_runtime_imports_and_wrong_architecture(self):
        reports = [("Machine: IMAGE_FILE_MACHINE_AMD64\n  Name: VCRUNTIME140.dll\n", "optional VC runtime"), ("Machine: IMAGE_FILE_MACHINE_I386\n  Name: KERNEL32.dll\n", "not x86-64")]
        for report, reason in reports:
            with patch.object(windows_vulkan, "find_tool", return_value="llvm-readobj.exe"), patch.object(windows_vulkan.subprocess, "check_output", return_value=report):
                with self.assertRaisesRegex(SystemExit, reason):
                    windows_vulkan.audit_loader(Path("fixture.dll"))

    def test_layer_guard_catches_state_but_accepts_method_locals_records_and_shader_text(self):
        source = '''// layer Comment { let ignored: u64 = 1; }
const SHADER: str = r#"layer Shader { let ignored: bool = true; }"#
pub layer Painter(how: Options = Options {}) needs { Device } {
    let count:
        u64 = 1;
    let shown: bool = false;
    let held: State = State {};
    fn draw() { let local: u64 = 2; let text: str = "layer Text { let ignored: f32 = 1.0; }" }
}
fn barriers() { let area = Area { layer: range.layer, layers: 1 }; let images: u64 = 0 }
'''
        self.assertEqual(layer_state.scalar_states(source), [(4, "Painter", "count", "u64"), (6, "Painter", "shown", "bool")])

    def test_layer_guard_fails_and_names_the_source_and_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "engine/refusals").mkdir(parents=True)
            (root / "engine/bad.blood").write_text("layer Bad { let kept: u32 = 0; }")
            (root / "engine/refusals/expected.blood").write_text("layer Expected { let kept: bool = false; }")
            (root / "engine/some_tests.blood").write_text("layer Test { let kept: u8 = 0; }")
            out = io.StringIO()
            with patch.object(layer_state, "ROOT", root), contextlib.redirect_stdout(out):
                self.assertEqual(layer_state.main(), 1)
            self.assertIn("engine/bad.blood:1", out.getvalue())
            self.assertIn("private record or Shared state", out.getvalue())
            self.assertNotIn("Expected", out.getvalue())

    def setUp(self):
        summary = patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""})
        summary.start()
        self.addCleanup(summary.stop)

    def test_windows_mixed_file_runs_the_cpu_test_and_keeps_failures(self):
        choices = {"choices": [{"name": "mixed.cpu", "path": "mixed/cases_tests.blood"}, {"name": "mixed.picture", "path": "mixed/cases_tests.blood"}, {"name": "caller.card", "path": "caller/gpu_tests.blood"}]}
        listed = type("Listed", (), {"returncode": 0, "stdout": json.dumps(choices)})()
        policy = {"files": {"mixed/cases_tests.blood": "needs a card"}, "tests": {}, "allow_tests": ["mixed.cpu"], "reason": "hosted runner"}
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "mixed").mkdir()
            (root / "mixed/cases_tests.blood").write_text("fixture")
            with patch.object(coverage, "ROOT", root), patch.object(coverage.subprocess, "run", return_value=listed), patch.object(coverage.subprocess, "call", return_value=3) as run, contextlib.redirect_stdout(out):
                self.assertEqual(coverage.windows(policy, ["mixed"]), 3)
        self.assertIn("--exact", run.call_args.args[0])
        self.assertIn("mixed.cpu", run.call_args.args[0])
        self.assertNotIn("mixed.picture", run.call_args.args[0])
        self.assertNotIn("caller.card", run.call_args.args[0])
        self.assertIn("mixed.picture", out.getvalue())

    def test_new_package_is_tested_and_failure_is_not_hidden_by_skip_report(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "workspace.blood").write_text('Workspace { members: ["engine/*"] }')
            for name in ("old", "new"):
                package = root / "engine" / name
                package.mkdir(parents=True)
                (package / "package.blood").write_text(f'Package {{ name: "{name}" }}')
                (package / "code.blood").write_text(f'namespace {name}\ntest "works" {{}}\n')
            (root / "docs/design").mkdir(parents=True)
            (root / "docs/design/coverage.json").write_text(json.dumps({"linux": {"packages": ["engine/old"], "reason": "needs a window"}}))
            out = io.StringIO()
            listing = {"choices": [{"name": "new.works", "path": "engine/new/code.blood"}, {"name": "old.works", "path": "engine/old/code.blood"}]}
            with patch.object(coverage, "ROOT", root), patch("sys.argv", ["coverage", "linux"]), patch.object(coverage, "inventory", return_value=listing), patch.object(coverage.subprocess, "call", return_value=7) as run, contextlib.redirect_stdout(out):
                self.assertEqual(coverage.main(), 7)
            self.assertIn("--exact", run.call_args.args[0])
            self.assertIn("new.works", run.call_args.args[0])
            self.assertNotIn("old.works", run.call_args.args[0])
            self.assertIn("old.works", out.getvalue())
            self.assertIn("not covered here: 1 named tests", out.getvalue())

    def test_root_shards_cover_each_test_once_and_keep_packages_together(self):
        tests = [{"name": f"{package}.{index}", "path": f"engine/{package}/tests.blood"}
                 for package, count in [("large", 17), ("other", 8), ("new", 3), ("small", 1), ("tiny", 1)] for index in range(count)]
        lanes = coverage.shards(tests)
        names = [test["name"] for lane in lanes for test in lane]
        self.assertCountEqual(names, [test["name"] for test in tests])
        self.assertEqual(len(names), len(set(names)))
        for package in ("large", "other", "new", "small", "tiny"):
            self.assertEqual(sum(any(test["name"].startswith(package + ".") for test in lane) for lane in lanes), 1)

    def test_tools_report_an_unfetched_native_package_without_passing_it_to_sack(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs/design").mkdir(parents=True)
            (root / "docs/design/coverage.json").write_text(json.dumps({"linux": {"optional_packages": ["engine/wgpu"], "optional_reason": "native library not fetched"}}))
            (root / "engine/wgpu").mkdir(parents=True)
            (root / "engine/wgpu/tests.blood").write_text('namespace wgpu\ntest "adapter" {}\n')
            output, errors = io.StringIO(), io.StringIO()
            with patch.object(coverage, "ROOT", root), patch.object(coverage, "members", return_value=["engine/wgpu", "engine/gpu", "examples/new", "tools/sack"]), patch("sys.argv", ["coverage", "tools-packages"]), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                self.assertEqual(coverage.main(), 0)
            self.assertEqual(output.getvalue().split(), ["engine/gpu", "examples/new"])
            self.assertIn("wgpu.adapter", errors.getvalue())
            self.assertIn("native library not fetched", errors.getvalue())

    def test_corrupted_cached_archive_is_never_executed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "workspace.blood").write_text('toolchain: "0.0.30"\n')
            downloads = root / ".ci-cache/downloads"
            downloads.mkdir(parents=True)
            (downloads / "blood-0.0.30-linux-x86_64.tar.gz").write_bytes(b"not the official archive")
            with patch.object(installer.platform, "system", return_value="Linux"), patch.object(installer.platform, "machine", return_value="x86_64"), patch.object(installer.subprocess, "check_output") as execute:
                with self.assertRaisesRegex(SystemExit, "SHA-256 mismatch"):
                    installer.install(root)
                execute.assert_not_called()

    def test_macos_arm64_selects_its_verified_archive_before_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "workspace.blood").write_text('toolchain: "0.0.30"\n')
            downloads = root / ".ci-cache/downloads"
            downloads.mkdir(parents=True)
            (downloads / "blood-0.0.30-macos-arm64.tar.gz").write_bytes(b"not the official archive")
            with patch.object(installer.platform, "system", return_value="Darwin"), patch.object(installer.platform, "machine", return_value="arm64"), patch.object(installer.subprocess, "check_output") as execute:
                with self.assertRaisesRegex(SystemExit, "blood-0.0.30-macos-arm64.tar.gz: SHA-256 mismatch"):
                    installer.install(root)
                execute.assert_not_called()

    def test_macos_intel_does_not_download_an_arm64_compiler(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "workspace.blood").write_text('toolchain: "0.0.30"\n')
            with patch.object(installer.platform, "system", return_value="Darwin"), patch.object(installer.platform, "machine", return_value="x86_64"), patch.object(installer.urllib.request, "urlopen") as download:
                with self.assertRaisesRegex(SystemExit, "no verified Blood release for Darwin/x86_64"):
                    installer.install(root)
                download.assert_not_called()

    def test_corrupted_cached_slang_is_not_extracted_or_executed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            downloads = root / ".ci-cache/downloads"
            downloads.mkdir(parents=True)
            (downloads / slang.NAME).write_bytes(b"not the official archive")
            with patch.object(slang.platform, "system", return_value="Darwin"), patch.object(slang.platform, "machine", return_value="arm64"), patch.object(slang.subprocess, "check_output") as execute, patch.object(slang.tarfile, "open") as extract:
                with self.assertRaisesRegex(SystemExit, "SHA-256 mismatch"):
                    slang.install(root)
                extract.assert_not_called()
                execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
