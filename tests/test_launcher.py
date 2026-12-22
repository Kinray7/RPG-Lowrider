#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for the standalone DualPaneUI launcher (no games are launched)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STANDALONE = HERE.parent
sys.path.insert(0, str(STANDALONE))

import dualpane_launcher as dl  # noqa: E402


def write_fake_pe(path: Path, bits: int) -> None:
    data = bytearray(0x100)
    data[0:2] = b"MZ"
    data[0x3C:0x40] = (0x80).to_bytes(4, "little")
    data[0x80:0x84] = b"PE\0\0"
    machine = 0x8664 if bits == 64 else 0x014C
    data[0x84:0x86] = machine.to_bytes(2, "little")
    path.write_bytes(data)


def make_game(root: Path, engine: str = "MZ", bits: int = 64) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "Game.exe"
    write_fake_pe(exe, bits)
    (root / "package.json").write_text(
        json.dumps({"name": "fixture", "main": "index.html", "window": {"width": 816}}),
        encoding="utf-8",
    )
    if engine == "MZ":
        (root / "js").mkdir(exist_ok=True)
        (root / "js" / "rmmz_core.js").write_text("// core\n", encoding="utf-8")
    else:
        (root / "www" / "js").mkdir(parents=True, exist_ok=True)
        (root / "www" / "js" / "rpg_core.js").write_text("// core\n", encoding="utf-8")
    return exe


class DetectionTests(unittest.TestCase):
    def test_detects_mz_64_and_mv_32(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            mz = dl.inspect_game(make_game(base / "mz", "MZ", 64))
            mv = dl.inspect_game(make_game(base / "mv", "MV", 32))
            self.assertEqual((mz.engine, mz.bits, mz.supported), ("MZ", 64, True))
            self.assertEqual((mv.engine, mv.bits, mv.supported), ("MV", 32, True))
            self.assertIn("目录式发布", mz.describe())

    def test_packaged_game_detected_but_not_silently_claimed_supported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "packed"
            root.mkdir()
            write_fake_pe(root / "Game.exe", 32)
            with zipfile.ZipFile(root / "package.nw", "w") as archive:
                archive.writestr("package.json", "{}")
                archive.writestr("www/js/rpg_core.js", "// core")
            info = dl.inspect_game(root)
            self.assertEqual(info.engine, "MV")
            self.assertTrue(info.packaged)
            self.assertFalse(info.supported)
            self.assertIn("package.nw", info.note)

    def test_unknown_engine_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write_fake_pe(root / "Game.exe", 64)
            (root / "package.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(dl.LaunchError):
                dl.inspect_game(root)

    def test_pe_bitness(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "x.exe"
            write_fake_pe(exe, 64)
            self.assertEqual(dl.read_pe_bits(exe), 64)
            write_fake_pe(exe, 32)
            self.assertEqual(dl.read_pe_bits(exe), 32)

    def test_resolves_custom_exe_name_and_ignores_helpers(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "CustomTitle"
            root.mkdir()
            write_fake_pe(root / "notification_helper.exe", 64)
            custom = root / "CustomTitle.exe"
            write_fake_pe(custom, 64)
            (root / "nw.dll").write_bytes(b"")
            (root / "js").mkdir()
            (root / "js" / "rmmz_core.js").write_text("// core\n", encoding="utf-8")
            (root / "index.html").write_text("<html></html>", encoding="utf-8")
            info = dl.inspect_game(root)
            self.assertEqual(info.exe, custom.resolve())
            self.assertEqual(info.engine, "MZ")
            self.assertTrue(info.supported)
            self.assertIn("package.json", info.note)

    def test_default_settings_do_not_auto_open_mtool(self) -> None:
        self.assertEqual(dl.DEFAULT_SETTINGS["mode"], "auto")
        self.assertFalse(dl.DEFAULT_SETTINGS["open_mtool"])


class MtoolHookOnlyTests(unittest.TestCase):
    def test_hook_only_does_not_launch_mtool_ui(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tool = base / "MTool" / "Tool"
            (tool / "loaders").mkdir(parents=True)
            (tool / "MTool.exe").write_text("", encoding="utf-8")
            (tool / "loaders" / "inject.exe").write_text("", encoding="utf-8")
            (tool / "loaders" / "mzHook.dll").write_text("", encoding="utf-8")
            game = dl.inspect_game(make_game(base / "game", "MZ", 64))
            shell = dl.build_launch_shell(
                game,
                "window.DualPaneUI={version:'t'};//RPGMakerDualPaneUI\n",
                base / "cache",
                side="remember",
                force_enable=True,
            )
            calls = []

            class DummyProc:
                pid = 1234

            orig_popen = dl._popen_detached
            orig_running = dl.mtool_ui_running
            try:
                dl._popen_detached = lambda args, cwd: (calls.append(([str(a) for a in args], str(cwd))), DummyProc())[1]
                dl.mtool_ui_running = lambda _tool_dir: False
                dl._start_through_mtool(shell, game, tool, lambda _m: None, open_mtool=False)
                self.assertEqual(len(calls), 1)
                self.assertTrue(calls[0][0][0].endswith("inject.exe"))
                calls.clear()
                dl._start_through_mtool(shell, game, tool, lambda _m: None, open_mtool=True)
                self.assertEqual(len(calls), 2)
                self.assertTrue(calls[1][0][0].endswith("MTool.exe"))
            finally:
                dl._popen_detached = orig_popen
                dl.mtool_ui_running = orig_running


class JsoncTests(unittest.TestCase):
    def test_comments_and_trailing_commas(self) -> None:
        text = """
        {
          // line comment
          "main": "www/index.html", /* block */
          "name": "a // not a comment",
          "values": [1, 2,],
        }
        """
        data = json.loads(dl._strip_jsonc(text))
        self.assertEqual(data["name"], "a // not a comment")
        self.assertEqual(data["values"], [1, 2])


class MtoolDiscoveryTests(unittest.TestCase):
    def test_normalize_variants_and_prefer_shared_install(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tool = base / "MTool" / "MTool" / "Tool"
            (tool / "loaders").mkdir(parents=True)
            (tool / "MTool.exe").write_text("", encoding="utf-8")
            (tool / "loaders" / "inject.exe").write_text("", encoding="utf-8")
            game_root = base / "games" / "some-game"
            game_root.mkdir(parents=True)
            # A stale bundled copy inside the game should not win over the shared one.
            local = game_root / "MTool" / "Tool"
            (local / "loaders").mkdir(parents=True)
            (local / "MTool.exe").write_text("", encoding="utf-8")
            (local / "loaders" / "inject.exe").write_text("", encoding="utf-8")
            info = dl.GameInfo(
                exe=game_root / "Game.exe",
                root=game_root,
                engine="MZ",
                bits=64,
                packaged=False,
                supported=True,
                note="",
            )
            self.assertEqual(dl.normalize_mtool_dir(tool.parent), tool.resolve())
            self.assertEqual(dl.normalize_mtool_dir(tool / "MTool.exe"), tool.resolve())
            self.assertEqual(dl.find_mtool_tool_dir(info), tool.resolve())


class LaunchShellTests(unittest.TestCase):
    PLUGIN = "window.DualPaneUI = { version: 'test' };\n// RPGMakerDualPaneUI\nwindow.__RPGMakerDualPaneUIInstalled = true;\n"

    def test_shell_keeps_original_bytes_and_writes_generated_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            exe = make_game(base / "game", "MZ", 64)
            root = exe.parent
            package_path = root / "package.json"
            original_package = package_path.read_bytes()
            (root / "data").mkdir()
            (root / "data" / "sentinel.txt").write_text("keep me", encoding="utf-8")
            (root / "original-inject.js").write_text("window.__originalInjectRan = true;\n", encoding="utf-8")
            package = json.loads(package_path.read_text(encoding="utf-8"))
            package["inject_js_end"] = "original-inject.js"
            package_path.write_text(json.dumps(package), encoding="utf-8")
            original_package = package_path.read_bytes()

            info = dl.inspect_game(root)
            cache = base / "cache"
            shell = dl.build_launch_shell(
                info,
                self.PLUGIN,
                cache,
                side="left",
                force_enable=True,
            )

            # The game directory itself is byte-for-byte untouched.
            self.assertEqual(package_path.read_bytes(), original_package)
            self.assertEqual(shell.game_exe.read_bytes(), (root / "Game.exe").read_bytes())
            self.assertTrue((shell.root / "data" / "sentinel.txt").is_file())
            self.assertTrue((root / "data" / "sentinel.txt").is_file())
            self.assertTrue(dl._is_reparse_point(shell.root / "data"))

            generated = json.loads(shell.package_json.read_text(encoding="utf-8"))
            self.assertEqual(generated["inject_js_end"], "dualpane-inject.js")
            self.assertEqual(generated["window"]["width"], 816)
            self.assertEqual(shell.plugin_js.read_text(encoding="utf-8"), self.PLUGIN)
            self.assertFalse(shell.status_file.exists())
            inject_text = shell.inject_js.read_text(encoding="utf-8")
            self.assertIn("window.__originalInjectRan = true", inject_text)
            self.assertIn("RPGMAKER_NAME", inject_text)
            self.assertIn("forceEnable", inject_text)
            self.assertIn('"side": "left"', inject_text)
            self.assertTrue((shell.root / dl.SHELL_MARKER).is_file())

            # Cleaning must not follow the junction into the original game folder.
            removed, skipped = dl.cleanup_shells(cache)
            self.assertEqual((removed, skipped), (1, 0))
            self.assertFalse(shell.root.exists())
            self.assertTrue((root / "data" / "sentinel.txt").is_file())
            self.assertEqual(package_path.read_bytes(), original_package)

    def test_cleanup_ignores_unmarked_directories(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            cache = Path(temp) / "cache"
            cache.mkdir()
            unrelated = cache / "not-ours"
            unrelated.mkdir()
            (unrelated / "keep.txt").write_text("x", encoding="utf-8")
            self.assertEqual(dl.cleanup_shells(cache), (0, 0))
            self.assertTrue((unrelated / "keep.txt").is_file())

    def test_shell_hijack_dlls_option(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            exe = make_game(base / "game", "MZ", 64)
            root = exe.parent
            (root / "injectPath").write_text("C:\\MTool\\mzHook.dll", encoding="utf-8")
            (root / "version.dll").write_bytes(b"hijack")
            (root / "winmm.dll").write_bytes(b"hijack")
            info = dl.inspect_game(root)
            self.assertTrue(dl.game_has_mtool_hijack(info))
            # Kept by default so direct launch uses MTool's hijack DLL once (no inject.exe conflict).
            shell_keep = dl.build_launch_shell(
                info, self.PLUGIN, base / "cache-keep", side="remember", force_enable=True,
                include_mtool_hijack=True,
            )
            self.assertTrue((shell_keep.root / "version.dll").exists())
            self.assertTrue((shell_keep.root / "winmm.dll").exists())
            self.assertTrue((shell_keep.root / "injectPath").exists())
            # Can be skipped for clean direct fallback.
            shell_skip = dl.build_launch_shell(
                info, self.PLUGIN, base / "cache-skip", side="remember", force_enable=True,
                include_mtool_hijack=False,
            )
            self.assertFalse((shell_skip.root / "injectPath").exists())
            self.assertFalse((shell_skip.root / "version.dll").exists())
            self.assertFalse((shell_skip.root / "winmm.dll").exists())
            self.assertTrue((root / "version.dll").is_file())

    def test_payload_matches_canonical_plugin_when_present(self) -> None:
        canonical = STANDALONE.parent / "dual-pane" / "RPGMakerDualPaneUI.js"
        payload = STANDALONE / "payload" / "RPGMakerDualPaneUI.js"
        if not canonical.is_file() or not payload.is_file():
            self.skipTest("standalone-only checkout")
        digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertEqual(digest(canonical), digest(payload))
        self.assertIn(f'var VERSION = "{dl.PLUGIN_VERSION}";', payload.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
