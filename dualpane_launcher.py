#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RPG Maker DualPaneUI standalone launcher.

Runs RPG Maker MV/MZ games through a temporary launch shell and injects the
bundled plugin with NW.js inject_js_end. The game directory is never edited.
Optionally launches the game through MTool's mzHook + MTool UI so MTool
translation keeps working.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import queue
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

APP_NAME = "DualPaneUI"
LAUNCHER_VERSION = "1.0.2"
PLUGIN_VERSION = "1.3.1"
PLUGIN_FILENAME = "RPGMakerDualPaneUI.js"
SIDE_CHOICES = ("remember", "right", "left", "top", "bottom")
MODE_CHOICES = ("auto", "mtool", "direct")
CREATE_FLAGS = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
SHELL_MARKER = ".dualpane-shell"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "last_game": "",
    "recent_games": [],
    "mtool_dir": "",
    "mode": "auto",
    "open_mtool": False,
    "side": "remember",
    "force_enable": True,
    "cache_dir": "",
}

IGNORED_EXE_NAMES = {
    "notification_helper.exe",
    "mtool.exe",
    "nw.exe",
    "setup.exe",
    "uninstall.exe",
    "inject.exe",
    "piddllinject64.exe",
    "pidfinder.exe",
    "cpuinstructioncheck.exe",
    "fontsetting.exe",
}
IGNORED_EXE_PREFIXES = (
    "unins",
    "crashpad",
    "unitycrashhandler",
    "vcredist",
    "vc_redist",
    "dxsetup",
)

ENGINE_MARKERS = (
    ("MZ", "js/rmmz_core.js"),
    ("MZ", "www/js/rmmz_core.js"),
    ("MV", "js/rpg_core.js"),
    ("MV", "www/js/rpg_core.js"),
)

MODE_LABELS = {"compact": "下移消息窗", "dual": "双区", "off": "原版"}

LogFn = Callable[[str], None]


class LaunchError(Exception):
    pass


def _noop_log(message: str) -> None:
    pass


def _safe_print(message: str) -> None:
    stream = sys.stdout
    if stream is None:
        return
    try:
        stream.write(message + "\n")
        stream.flush()
    except Exception:
        pass


def resource_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def launcher_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def find_plugin_source() -> Path:
    candidates: List[Path] = []
    env_path = os.environ.get("DUALPANEUI_PLUGIN")
    if env_path:
        candidates.append(Path(env_path).expanduser())
    here = Path(__file__).resolve().parent
    exe_dir = Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False):
        candidates.append(exe_dir / PLUGIN_FILENAME)
        candidates.append(resource_dir() / PLUGIN_FILENAME)
    else:
        candidates.append(here / "payload" / PLUGIN_FILENAME)
        candidates.append(here / PLUGIN_FILENAME)
        candidates.append(here.parent / "dual-pane" / PLUGIN_FILENAME)
        candidates.append(exe_dir / PLUGIN_FILENAME)
    for candidate in candidates:
        try:
            if not candidate.is_file():
                continue
            text = candidate.read_text(encoding="utf-8-sig")
        except OSError:
            continue
        if "RPGMakerDualPaneUI" in text and "window.DualPaneUI" in text:
            return candidate.resolve()
    raise LaunchError(
        "找不到插件源 " + PLUGIN_FILENAME +
        "。源码运行时请保留 ../dual-pane/" + PLUGIN_FILENAME +
        " 或 standalone/payload/" + PLUGIN_FILENAME + "。"
    )


def read_plugin_source() -> Tuple[Path, str]:
    path = find_plugin_source()
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise LaunchError("读取插件源失败：" + str(exc)) from exc
    return path, text


# ---------------------------------------------------------------------------
# Game detection
# ---------------------------------------------------------------------------


@dataclass
class GameInfo:
    exe: Path
    root: Path
    engine: str
    bits: int
    packaged: bool
    supported: bool
    note: str

    @property
    def name(self) -> str:
        return self.root.name

    def describe(self) -> str:
        bits = f"{self.bits} 位" if self.bits else "位数未知"
        release = "package.nw 打包" if self.packaged else "目录式发布"
        return f"RPG Maker {self.engine} · {bits} · {release}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "exe": str(self.exe),
            "root": str(self.root),
            "engine": self.engine,
            "bits": self.bits,
            "packaged": self.packaged,
            "supported": self.supported,
            "note": self.note,
        }


def _find_game_exe_in_dir(directory: Path) -> Optional[Path]:
    for name in ("Game.exe", "game.exe"):
        candidate = directory / name
        if candidate.is_file():
            return candidate.resolve()
    candidates: List[Path] = []
    try:
        entries = list(directory.iterdir())
    except OSError:
        return None
    for entry in entries:
        if not entry.is_file() or entry.suffix.lower() != ".exe":
            continue
        low = entry.name.lower()
        if low in IGNORED_EXE_NAMES or any(low.startswith(p) for p in IGNORED_EXE_PREFIXES):
            continue
        if read_pe_bits(entry) in (32, 64):
            candidates.append(entry.resolve())
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    # Prefer an exe with RPG Maker / NW.js marker files beside it.
    has_nw_runtime = (directory / "nw.dll").is_file() or (directory / "node.dll").is_file()
    if has_nw_runtime:
        for candidate in candidates:
            if candidate.stem.lower() == "game":
                return candidate
        # Prefer the exe whose name matches the folder name, else largest (not tiny helper).
        dir_low = directory.name.lower()
        for candidate in candidates:
            if candidate.stem.lower() == dir_low:
                return candidate
        candidates.sort(key=lambda p: p.stat().st_size, reverse=True)
        return candidates[0]
    return candidates[0]


def resolve_game_exe(path_text: str | Path) -> Path:
    try:
        path = Path(str(path_text).strip().strip('"')).expanduser()
        path = path.resolve()
    except OSError:
        path = Path(str(path_text).strip().strip('"')).expanduser().absolute()
    if path.is_dir():
        found = _find_game_exe_in_dir(path)
        if found:
            return found
        raise LaunchError("所选文件夹根目录没有找到游戏程序（.exe），请直接选择游戏可执行文件。")
    if not path.is_file():
        raise LaunchError("找不到游戏程序：" + str(path))
    return path


def read_pe_bits(exe: Path) -> int:
    try:
        with exe.open("rb") as handle:
            if handle.read(2) != b"MZ":
                return 0
            handle.seek(0x3C)
            offset_bytes = handle.read(4)
            if len(offset_bytes) != 4:
                return 0
            offset = int.from_bytes(offset_bytes, "little")
            if offset <= 0 or offset > 64 * 1024 * 1024:
                return 0
            handle.seek(offset)
            if handle.read(4) != b"PE\0\0":
                return 0
            machine = int.from_bytes(handle.read(2), "little")
    except OSError:
        return 0
    if machine == 0x8664:
        return 64
    if machine == 0x014C:
        return 32
    return 0


def _engine_from_zip(path: Path) -> Optional[str]:
    try:
        with zipfile.ZipFile(path) as archive:
            names = {name.replace("\\", "/").lstrip("./").lower() for name in archive.namelist()}
    except (OSError, zipfile.BadZipFile):
        return None
    for engine, rel in ENGINE_MARKERS:
        if rel.lower() in names:
            return engine
    return None


def inspect_game(path_text: str | Path) -> GameInfo:
    exe = resolve_game_exe(path_text)
    root = exe.parent
    bits = read_pe_bits(exe)
    engine: Optional[str] = None
    packaged = False

    for archive_name in ("package.nw", "app.nw"):
        archive = root / archive_name
        if archive.is_file():
            engine = _engine_from_zip(archive)
            if engine:
                packaged = True
                break

    if engine is None:
        for candidate_engine, rel in ENGINE_MARKERS:
            if (root / rel).is_file():
                engine = candidate_engine
                break

    if engine is None:
        raise LaunchError(
            "未识别为 RPG Maker MV/MZ（目录式发布需要包含 js/rmmz_core.js，"
            "或 www/js/rmmz_core.js / www/js/rpg_core.js）。不会盲目启动其它引擎。"
        )

    package_json = root / "package.json"
    has_index = (root / "index.html").is_file() or (root / "www" / "index.html").is_file()
    if packaged:
        supported = False
        note = "检测到 package.nw 打包。当前版本只支持目录式发布，不会修改该游戏文件。"
    elif not package_json.is_file() and has_index:
        supported = True
        note = "未找到 package.json，启动时会在缓存壳中自动生成最小配置。"
    elif not package_json.is_file():
        supported = False
        note = "缺少 package.json 和 index.html，无法生成不改原文件的启动壳。"
    else:
        supported = True
        note = ""

    return GameInfo(
        exe=exe,
        root=root,
        engine=engine,
        bits=bits,
        packaged=packaged,
        supported=supported,
        note=note,
    )


# ---------------------------------------------------------------------------
# package.json helpers (supports comments / trailing commas)
# ---------------------------------------------------------------------------


def _strip_jsonc(text: str) -> str:
    out: List[str] = []
    i = 0
    length = len(text)
    in_string = False
    escaped = False
    while i < length:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < length else ""
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            i += 2
            while i < length and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < length and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1

    cleaned = "".join(out)
    result: List[str] = []
    in_string = False
    escaped = False
    i = 0
    while i < len(cleaned):
        ch = cleaned[i]
        if in_string:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            result.append(ch)
            i += 1
            continue
        if ch == ",":
            j = i + 1
            while j < len(cleaned) and cleaned[j].isspace():
                j += 1
            if j < len(cleaned) and cleaned[j] in "}]":
                i += 1
                continue
        result.append(ch)
        i += 1
    return "".join(result)


def load_package_json(path: Path) -> Dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise LaunchError("读取 package.json 失败：" + str(exc)) from exc
    for text in (raw, _strip_jsonc(raw)):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise LaunchError("无法解析 package.json：" + str(path))


# ---------------------------------------------------------------------------
# MTool discovery
# ---------------------------------------------------------------------------


def normalize_mtool_dir(path_text: str | Path | None) -> Optional[Path]:
    if not path_text:
        return None
    try:
        raw = Path(str(path_text).strip().strip('"')).expanduser()
    except (ValueError, OSError):
        return None
    bases = [raw]
    if raw.is_file():
        bases.insert(0, raw.parent)
    candidates: List[Path] = []
    for base in bases:
        candidates.extend([
            base,
            base / "Tool",
            base / "MTool" / "Tool",
            base.parent,
            base.parent / "Tool",
        ])
    seen = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate.absolute()
        key = str(resolved).lower()
        if key in seen:
            continue
        seen.add(key)
        if (resolved / "MTool.exe").is_file() and (resolved / "loaders" / "inject.exe").is_file():
            return resolved
    return None


def find_mtool_tool_dir(game: GameInfo, hint: str | Path | None = None) -> Optional[Path]:
    seen = set()

    def accept(path_text: str | Path | None) -> Optional[Path]:
        directory = normalize_mtool_dir(path_text)
        if not directory:
            return None
        key = str(directory).lower()
        if key in seen:
            return None
        seen.add(key)
        return directory

    result = accept(hint)
    if result:
        return result

    # Prefer an installation shared by the game library (an ancestor folder)
    # over an old copy bundled inside the game folder.
    ancestors: List[Path] = []
    parent = game.root.parent
    for _ in range(8):
        ancestors.append(parent)
        if parent.parent == parent:
            break
        parent = parent.parent

    for ancestor in ancestors:
        for candidate in (
            ancestor / "MTool" / "Tool",
            ancestor / "MTool" / "MTool" / "Tool",
            ancestor / "MTool",
            ancestor / "Tool",
        ):
            result = accept(candidate)
            if result:
                return result
        try:
            children = list(ancestor.iterdir())
        except OSError:
            children = []
        for child in children:
            if not child.is_dir() or "mtool" not in child.name.lower():
                continue
            for candidate in (child / "Tool", child / "MTool" / "Tool", child):
                result = accept(candidate)
                if result:
                    return result

    # Last resort: a copy shipped inside the game directory.
    for candidate in (
        game.root / "MTool" / "Tool",
        game.root / "MTool" / "MTool" / "Tool",
        game.root / "MTool",
    ):
        result = accept(candidate)
        if result:
            return result
    return None


# ---------------------------------------------------------------------------
# Win32 process enumeration (for cache safety / MTool running detection)
# ---------------------------------------------------------------------------


def iter_process_paths() -> Optional[List[Tuple[int, str]]]:
    if os.name != "nt":
        return None
    try:
        from ctypes import wintypes

        TH32CS_SNAPPROCESS = 0x00000002
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", wintypes.WCHAR * 260),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = wintypes.BOOL
        kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wintypes.BOOL
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        invalid_handle = ctypes.c_void_p(-1).value
        if not snapshot or snapshot == invalid_handle:
            return None
        entries: List[Tuple[int, str]] = []
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            handle = kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION, False, entry.th32ProcessID
            )
            if handle:
                buffer = ctypes.create_unicode_buffer(32768)
                size = wintypes.DWORD(len(buffer))
                if kernel32.QueryFullProcessImageNameW(
                    handle, 0, buffer, ctypes.byref(size)
                ):
                    entries.append((int(entry.th32ProcessID), buffer.value))
                kernel32.CloseHandle(handle)
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
        kernel32.CloseHandle(snapshot)
        return entries
    except Exception:
        return None


def _norm_path(path: Path | str) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def mtool_ui_running(tool_dir: Path) -> bool:
    entries = iter_process_paths()
    if not entries:
        return False
    target = _norm_path(tool_dir.resolve())
    for _, image_path in entries:
        try:
            image = Path(image_path)
            if image.name.lower() in ("mtool.exe", "nw.exe") and _norm_path(image.parent) == target:
                return True
        except OSError:
            continue
    return False


def shell_in_use(shell_dir: Path) -> bool:
    entries = iter_process_paths()
    if entries is None:
        # Without process enumeration we cannot prove the shell is idle.
        return True
    prefix = _norm_path(shell_dir) + os.sep
    for _, image_path in entries:
        if _norm_path(image_path).startswith(prefix):
            return True
    return False


# ---------------------------------------------------------------------------
# Temporary launch shell
# ---------------------------------------------------------------------------


@dataclass
class LaunchShell:
    root: Path
    game_exe: Path
    package_json: Path
    inject_js: Path
    plugin_js: Path
    status_file: Path
    linked_files: int
    copied_files: int
    junction_dirs: int


INJECT_TEMPLATE = r'''
(function () {
  "use strict";
  var pluginPath = @@PLUGIN@@;
  var statusPath = @@STATUS@@;
  var launchOptions = @@BOOTSTRAP@@;
  var fs = null;
  try { fs = require("fs"); } catch (e) {}
  var state = {
    ok: false, installed: false, active: false, booted: false,
    version: null, engine: "", layout: null, reason: "", ts: 0
  };
  function emit(patch) {
    try {
      for (var key in patch) {
        if (Object.prototype.hasOwnProperty.call(patch, key)) {
          state[key] = patch[key];
        }
      }
      state.ts = Date.now();
      if (fs) { fs.writeFileSync(statusPath, JSON.stringify(state)); }
    } catch (e) {}
    window.__DualPaneUIStartupStatus = state;
  }
  function coreReady() {
    try {
      return typeof window.PluginManager !== "undefined" &&
        typeof window.Graphics !== "undefined" &&
        typeof window.Scene_Base !== "undefined" &&
        typeof window.Window_Base !== "undefined" &&
        typeof window.WindowLayer !== "undefined" &&
        typeof window.Sprite !== "undefined" &&
        typeof window.Bitmap !== "undefined" &&
        typeof window.SceneManager !== "undefined";
    } catch (e) { return false; }
  }
  function isReady(layout) {
    if (!layout) { return false; }
    if (typeof layout.ready === "boolean") { return layout.ready; }
    return !!(layout.active && layout.baseWidth > 0 && layout.baseHeight > 0);
  }
  function applyLaunchOptions(api) {
    try {
      if (!api) { return; }
      if (launchOptions.forceEnable) {
        var patch = { enabled: true };
        if (launchOptions.side) { patch.side = launchOptions.side; }
        if (typeof api.applyConfig === "function") {
          api.applyConfig(patch);
        } else if (typeof api.setEnabled === "function") {
          api.setEnabled(true);
        }
      } else if (launchOptions.side && typeof api.setSide === "function") {
        api.setSide(launchOptions.side);
      }
    } catch (e) {}
  }
  function startWatch() {
    var started = Date.now();
    var timer = setInterval(function () {
      try {
        var api = window.DualPaneUI;
        var layout = api && api.layout ? api.layout() : null;
        var engine = (typeof Utils !== "undefined" && Utils.RPGMAKER_NAME) ? Utils.RPGMAKER_NAME : "";
        if (isReady(layout)) {
          clearInterval(timer);
          emit({
            ok: true, installed: true, active: true, booted: true,
            version: api.version, engine: engine, layout: layout, reason: ""
          });
        } else if (Date.now() - started > 45000) {
          clearInterval(timer);
          emit({
            ok: false, installed: !!api,
            active: !!(layout && layout.active),
            booted: !!(layout && layout.booted),
            version: api && api.version, engine: engine, layout: layout,
            reason: "等待游戏进入可布局场景超时（游戏可能仍在加载、黑屏或已关闭）"
          });
        }
      } catch (e) {
        clearInterval(timer);
        emit({ reason: String(e && e.stack || e) });
      }
    }, 150);
  }
  var waitTicks = 0;
  var waitTimer = setInterval(function () {
    waitTicks++;
    try {
      if (!coreReady()) {
        if (waitTicks > 1200) {
          clearInterval(waitTimer);
          emit({ reason: "等待 RPG Maker 核心脚本超时；该游戏可能不是受支持的 MV/MZ 目录发布" });
        }
        return;
      }
      clearInterval(waitTimer);
      if (typeof window.DualPaneUI === "undefined" && !window.__RPGMakerDualPaneUIInstalled) {
        window.__DualPaneUIBootstrap = launchOptions.pluginDefaults || {};
        if (!fs) { throw new Error("Node fs 不可用，无法读取启动器插件文件"); }
        var source = fs.readFileSync(pluginPath, "utf8");
        var element = document.createElement("script");
        element.textContent = source + "\n//# sourceURL=dualpane-plugin.js";
        (document.head || document.documentElement).appendChild(element);
        if (typeof window.DualPaneUI === "undefined") {
          try { (0, eval)(source + "\n//# sourceURL=dualpane-plugin-eval.js"); } catch (e) {}
        }
      }
      if (typeof window.DualPaneUI === "undefined") {
        emit({
          installed: false, active: false, booted: false, version: null,
          reason: "插件已执行但未找到 DualPaneUI；可能是引擎版本不受支持"
        });
        return;
      }
      applyLaunchOptions(window.DualPaneUI);
      emit({
        installed: true,
        active: !!window.DualPaneUI.isEnabled(),
        booted: false,
        version: window.DualPaneUI.version
      });
      startWatch();
    } catch (e) {
      clearInterval(waitTimer);
      emit({ reason: String(e && e.stack || e) });
    }
  }, 50);
})();
'''


def _replace_js_placeholders(template: str, values: Dict[str, str]) -> str:
    result = template
    for key, value in values.items():
        result = result.replace(key, value)
    return result


def _create_junction(target: Path, link: Path) -> None:
    try:
        import _winapi  # type: ignore

        _winapi.CreateJunction(str(target), str(link))
        if link.exists():
            return
    except Exception:
        pass
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode("mbcs", "replace") if completed.stderr else ""
        raise LaunchError(f"创建目录联接失败：{link} → {target} {detail}".strip())


def _is_reparse_point(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except OSError:
        return False
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)) or stat.S_ISLNK(info.st_mode)


def remove_shell(shell_dir: Path) -> None:
    """Remove a launch shell without following junctions or deleting originals."""
    try:
        if not shell_dir.exists():
            return
        for entry in list(shell_dir.iterdir()):
            reparse = _is_reparse_point(entry)
            if reparse:
                try:
                    os.rmdir(entry)
                except OSError:
                    try:
                        entry.unlink()
                    except OSError as exc:
                        raise LaunchError(f"清理启动缓存失败（游戏可能仍在运行）：{entry} ({exc})") from exc
            elif entry.is_dir():
                raise LaunchError(f"启动缓存中出现非联接目录，停止清理：{entry}")
            else:
                try:
                    entry.unlink()
                except OSError as exc:
                    raise LaunchError(f"清理启动缓存失败（游戏可能仍在运行）：{entry} ({exc})") from exc
        shell_dir.rmdir()
    except LaunchError:
        raise
    except OSError as exc:
        raise LaunchError(f"清理启动缓存失败（游戏可能仍在运行）：{shell_dir} ({exc})") from exc


def _same_drive(path_a: Path, path_b: Path) -> bool:
    return bool(path_a.drive) and path_a.drive.lower() == path_b.drive.lower()


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child_s = os.path.normcase(os.path.abspath(str(child)))
        parent_s = os.path.normcase(os.path.abspath(str(parent)))
        return os.path.commonpath([child_s, parent_s]) == parent_s
    except (ValueError, OSError):
        return False


def _ensure_writable_dir(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".dpui-write-test"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def choose_cache_root(
    game_root: Path, explicit: Optional[str | Path], log: LogFn = _noop_log
) -> Path:
    if explicit:
        candidate = Path(explicit).expanduser()
        if _is_within(candidate, game_root):
            raise LaunchError("缓存目录不能位于游戏目录内部。")
        if _ensure_writable_dir(candidate):
            return candidate.resolve()
        raise LaunchError("指定的缓存目录不可写：" + str(candidate))
    env_path = os.environ.get("DUALPANEUI_CACHE_DIR")
    if env_path:
        candidate = Path(env_path).expanduser()
        if not _is_within(candidate, game_root) and _ensure_writable_dir(candidate):
            return candidate.resolve()

    candidates: List[Path] = []
    here = launcher_dir()
    if here.drive and _same_drive(here, game_root) and not _is_within(here, game_root):
        candidates.append(here / "cache")
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        local_cache = Path(local_app_data) / "DualPaneUI" / "cache"
        if _same_drive(local_cache, game_root):
            candidates.append(local_cache)
    drive = game_root.drive
    if drive and drive.lower() != "c:":
        candidates.append(Path(drive + "\\") / "DualPaneUI-Cache")
    if local_app_data:
        candidates.append(Path(local_app_data) / "DualPaneUI" / "cache")
    candidates.append(Path(tempfile.gettempdir()) / "DualPaneUI" / "cache")

    seen = set()
    for candidate in candidates:
        key = str(candidate).lower()
        if key in seen:
            continue
        seen.add(key)
        if _is_within(candidate, game_root):
            continue
        if _ensure_writable_dir(candidate):
            log("缓存目录：" + str(candidate.resolve()))
            return candidate.resolve()
    raise LaunchError("找不到可写的启动缓存目录；可用 --cache-dir 指定。")


def _slug(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_")
    return slug[:24] or "game"


def game_has_mtool_hijack(game: GameInfo) -> bool:
    return (game.root / "injectPath").is_file() and (
        (game.root / "version.dll").is_file() or (game.root / "winmm.dll").is_file()
    )


def build_launch_shell(
    game: GameInfo,
    plugin_source: str,
    cache_root: Path,
    side: str,
    force_enable: bool,
    log: LogFn = _noop_log,
    include_mtool_hijack: bool = True,
) -> LaunchShell:
    if not game.supported:
        raise LaunchError(game.note or "当前游戏目录结构不受支持。")
    if side not in SIDE_CHOICES:
        raise LaunchError("无效的停靠方向：" + str(side))

    game_key = hashlib.sha1(str(game.root).casefold().encode("utf-8")).hexdigest()[:10]
    base_name = f"{_slug(game.name)}_{game_key}"
    base_shell = cache_root / base_name
    shell_dir = base_shell
    if base_shell.exists() and shell_in_use(base_shell):
        shell_dir = cache_root / f"{base_name}_{time.strftime('%Y%m%d_%H%M%S')}_{os.getpid()}_{secrets.token_hex(2)}"
        log("上次的启动壳仍在使用，改用独立启动壳：" + shell_dir.name)
    elif base_shell.exists():
        remove_shell(base_shell)

    shell_dir.mkdir(parents=True, exist_ok=True)
    marker = {
        "app": APP_NAME,
        "launcher": LAUNCHER_VERSION,
        "plugin": PLUGIN_VERSION,
        "game": str(game.exe),
        "created": time.time(),
    }
    (shell_dir / SHELL_MARKER).write_text(
        json.dumps(marker, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    generated_names = {
        "package.json",
        "dualpane-inject.js",
        "dualpane-plugin.js",
        "dualpane-status.json",
        SHELL_MARKER.lower(),
    }
    has_mtool_hijack = (game.root / "injectPath").is_file()
    if has_mtool_hijack and not include_mtool_hijack:
        generated_names.update({"version.dll", "winmm.dll", "injectpath"})
        log("已在启动壳中跳过 MTool 劫持文件，改用纯净直接启动。")
    elif has_mtool_hijack:
        log("检测到原游戏自带 MTool 劫持文件（version.dll/winmm.dll），将直接拉起避免重复注入。")
    linked = 0
    copied = 0
    junctions = 0

    try:
        src_package = game.root / "package.json"
        if src_package.is_file():
            package = load_package_json(src_package)
        else:
            main_html = "www/index.html" if (game.root / "www" / "index.html").is_file() else "index.html"
            package = {
                "name": game.name,
                "main": main_html,
                "js-flags": "--expose-gc",
                "window": {"title": game.name, "width": 816, "height": 624, "position": "center"},
            }
            log(f"未找到原 package.json，已生成最小配置（main={main_html}）")
        original_inject = package.get("inject_js_end")
        original_inject_code = ""
        if isinstance(original_inject, str) and original_inject.strip():
            original_file = Path(original_inject)
            if not original_file.is_absolute():
                original_file = game.root / original_file
            try:
                if original_file.is_file():
                    original_inject_code = original_file.read_text(encoding="utf-8-sig")
                else:
                    log(f"注意：原 package.json 的 inject_js_end 指向的文件不存在，已跳过：{original_file.name}")
            except OSError:
                log(f"注意：无法读取原 inject_js_end 文件：{original_file.name}")

        for entry in game.root.iterdir():
            if entry.name.lower() in generated_names:
                continue
            if entry.name.lower() in ("package.nw", "app.nw") and game.packaged:
                continue
            target = shell_dir / entry.name
            if entry.is_dir():
                _create_junction(entry, target)
                junctions += 1
            elif entry.is_file():
                try:
                    os.link(entry, target)
                    linked += 1
                except OSError:
                    shutil.copy2(entry, target)
                    copied += 1

        plugin_path = shell_dir / "dualpane-plugin.js"
        plugin_path.write_text(plugin_source, encoding="utf-8")
        status_path = shell_dir / "dualpane-status.json"

        plugin_defaults: Dict[str, Any] = {}
        if side != "remember":
            plugin_defaults["side"] = side
        launch_options = {
            "forceEnable": bool(force_enable),
            "side": None if side == "remember" else side,
            "pluginDefaults": plugin_defaults,
        }
        inject_text = _replace_js_placeholders(
            INJECT_TEMPLATE,
            {
                "@@PLUGIN@@": json.dumps(plugin_path.as_posix(), ensure_ascii=False),
                "@@STATUS@@": json.dumps(status_path.as_posix(), ensure_ascii=False),
                "@@BOOTSTRAP@@": json.dumps(launch_options, ensure_ascii=False),
            },
        )
        if original_inject_code:
            inject_text = original_inject_code + "\n" + inject_text
        inject_path = shell_dir / "dualpane-inject.js"
        inject_path.write_text(inject_text, encoding="utf-8")

        package["inject_js_end"] = "dualpane-inject.js"
        package_path = shell_dir / "package.json"
        package_path.write_text(
            json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:
        try:
            remove_shell(shell_dir)
        except LaunchError:
            pass
        raise

    log(
        "启动壳已准备：目录联接 "
        + str(junctions)
        + "，硬链接 "
        + str(linked)
        + "，复制 "
        + str(copied)
        + "（原游戏目录未改动）"
    )
    return LaunchShell(
        root=shell_dir,
        game_exe=shell_dir / game.exe.name,
        package_json=shell_dir / "package.json",
        inject_js=shell_dir / "dualpane-inject.js",
        plugin_js=shell_dir / "dualpane-plugin.js",
        status_file=shell_dir / "dualpane-status.json",
        linked_files=linked,
        copied_files=copied,
        junction_dirs=junctions,
    )


def cleanup_shells(cache_root: Path, log: LogFn = _noop_log) -> Tuple[int, int]:
    if not cache_root.is_dir():
        return 0, 0
    removed = 0
    skipped = 0
    for child in list(cache_root.iterdir()):
        if not child.is_dir() or _is_reparse_point(child):
            continue
        if not (child / SHELL_MARKER).is_file():
            continue
        if shell_in_use(child):
            skipped += 1
            log("跳过运行中的启动壳：" + child.name)
            continue
        try:
            remove_shell(child)
            removed += 1
        except LaunchError as exc:
            skipped += 1
            log(str(exc))
    return removed, skipped


def known_cache_roots(settings: Dict[str, Any], game: Optional[GameInfo] = None) -> List[Path]:
    candidates: List[Path] = []
    if settings.get("cache_dir"):
        candidates.append(Path(str(settings["cache_dir"])).expanduser())
    candidates.append(launcher_dir() / "cache")
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "DualPaneUI" / "cache")
    if game and game.supported:
        try:
            candidates.append(choose_cache_root(game.root, None))
        except LaunchError:
            pass
    for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
        drive = Path(letter + ":\\")
        if drive.exists():
            candidates.append(drive / "DualPaneUI-Cache")
    result: List[Path] = []
    seen = set()
    for candidate in candidates:
        try:
            key = str(candidate.resolve()).lower()
        except OSError:
            key = str(candidate).lower()
        if key in seen or not candidate.is_dir():
            continue
        seen.add(key)
        result.append(candidate)
    return result


# ---------------------------------------------------------------------------
# Start / inject
# ---------------------------------------------------------------------------


def _popen_detached(args: Sequence[str | Path], cwd: Path) -> subprocess.Popen:
    try:
        return subprocess.Popen(
            [str(arg) for arg in args],
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_FLAGS if os.name == "nt" else 0,
            close_fds=True,
        )
    except OSError as exc:
        raise LaunchError(f"启动进程失败：{args[0]} ({exc})") from exc


def hook_for(game: GameInfo, tool_dir: Path) -> Path:
    if game.bits == 64:
        name = "mzHook.dll"
    elif game.bits == 32:
        name = "mzHook32.dll"
    else:
        raise LaunchError("无法识别游戏程序的 32/64 位，MTool 模式无法选择 mzHook。")
    hook = tool_dir / "loaders" / name
    if not hook.is_file():
        raise LaunchError(f"MTool 缺少 {name}：{hook}")
    return hook


def _start_direct(shell: LaunchShell) -> subprocess.Popen:
    return _popen_detached([shell.game_exe], shell.root)


def _start_through_mtool(
    shell: LaunchShell,
    game: GameInfo,
    tool_dir: Path,
    log: LogFn,
    open_mtool: bool = False,
) -> int:
    hook = hook_for(game, tool_dir)
    inject = tool_dir / "loaders" / "inject.exe"
    if not inject.is_file():
        raise LaunchError("MTool 缺少 loaders/inject.exe：" + str(inject))

    # Keep the game working directory at the launch shell root, like the
    # original "与工具一同启动.bat" does for the game directory.
    process = _popen_detached([inject, shell.game_exe, hook], shell.root)
    log(f"已预先挂上 MTool 钩子：{hook.name}（不会自动弹出 MTool 主界面）")
    if open_mtool:
        ui = tool_dir / "MTool.exe"
        if not ui.is_file():
            ui = tool_dir / "nw.exe"
        if not ui.is_file():
            raise LaunchError("MTool 目录里没有 MTool.exe / nw.exe：" + str(tool_dir))
        time.sleep(0.8)
        if mtool_ui_running(tool_dir):
            log("检测到 MTool 已在运行，沿用现有会话。")
        else:
            _popen_detached([ui, tool_dir], tool_dir)
            log("MTool 主程序已启动。")
    elif mtool_ui_running(tool_dir):
        log("检测到 MTool 已在运行，游戏会自动连上。")
    return int(process.pid)


def _status_messages(status: Dict[str, Any]) -> str:
    layout = status.get("layout") or {}
    mode = layout.get("mode") or layout.get("layoutMode") or "?"
    version = status.get("version") or "?"
    engine = status.get("engine") or layout.get("engine") or ""
    parts = [f"插件 v{version}"]
    if engine:
        parts.append(str(engine))
    if mode in MODE_LABELS:
        parts.append(MODE_LABELS[mode])
    parts.append(
        f"画布 {layout.get('renderWidth', '?')}×{layout.get('renderHeight', '?')}"
    )
    if "bottomBlank" in layout or "messageShift" in layout:
        parts.append(f"底部空白 {layout.get('bottomBlank', layout.get('messageShift'))}px")
    if "windowScale" in layout:
        parts.append(f"窗口 {int(round(float(layout.get('windowScale', 1)) * 100))}%")
    return "，".join(parts)


def wait_for_status(
    shell: LaunchShell,
    timeout: float,
    log: LogFn,
    abort_check: Optional[Callable[[], bool]] = None,
) -> Dict[str, Any]:
    deadline = time.time() + timeout
    last: Dict[str, Any] = {}
    last_phase = None
    while time.time() < deadline:
        if shell.status_file.is_file():
            try:
                data = json.loads(shell.status_file.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError):
                data = None
            if isinstance(data, dict):
                last = data
                if data.get("reason"):
                    return data
                if data.get("installed") and data.get("booted") and last_phase != "ready":
                    log("启动器插件已加载，等待布局激活…")
                    last_phase = "ready"
                elif data.get("installed") and last_phase not in ("installed", "ready"):
                    log("启动器插件已加载。")
                    last_phase = "installed"
                if data.get("ok"):
                    return data
        if abort_check and abort_check():
            raise LaunchError("游戏进程在注入完成前退出。")
        time.sleep(0.2)
    if last:
        last = dict(last)
        if not last.get("reason"):
            last["reason"] = f"等待注入超时（{int(timeout)} 秒）"
        return last
    return {"ok": False, "reason": f"等待注入超时（{int(timeout)} 秒），没有收到插件状态文件"}


def launch_game(
    game_path: str | Path,
    mode: str = "auto",
    mtool_dir: Optional[str | Path] = None,
    open_mtool: bool = False,
    side: str = "remember",
    force_enable: bool = True,
    cache_dir: Optional[str | Path] = None,
    timeout: float = 60.0,
    log: LogFn = _noop_log,
) -> Dict[str, Any]:
    if mode not in MODE_CHOICES:
        raise LaunchError("无效启动方式：" + str(mode))
    if side not in SIDE_CHOICES:
        raise LaunchError("无效停靠方向：" + str(side))

    game = inspect_game(game_path)
    log(f"已识别：{game.describe()}")
    log(f"游戏程序：{game.exe}")
    if not game.supported:
        raise LaunchError(game.note or "该游戏目录暂不支持。")

    resolved_mode = mode
    tool_dir: Optional[Path] = None
    use_hijack = False
    if mode in ("auto", "mtool"):
        tool_dir = normalize_mtool_dir(mtool_dir) or find_mtool_tool_dir(game, mtool_dir)
        use_hijack = game_has_mtool_hijack(game)
        if use_hijack:
            resolved_mode = "mtool"
            log("使用游戏自带的 MTool 劫持加载（跳过 inject.exe，避免双重注入崩溃）。")
        elif tool_dir:
            resolved_mode = "mtool"
            log(f"已发现 MTool：{tool_dir}")
        elif mode == "mtool":
            raise LaunchError("未找到 MTool。请选择包含 MTool.exe 和 loaders/inject.exe 的 Tool 目录，或改用自动/直接启动。")
        else:
            resolved_mode = "direct"
            log("未发现 MTool，将直接启动游戏。")
    if resolved_mode == "mtool" and tool_dir and not use_hijack:
        hook_for(game, tool_dir)

    plugin_path, plugin_source = read_plugin_source()
    log(f"插件源：{plugin_path} (v{PLUGIN_VERSION})")
    cache_root = choose_cache_root(game.root, cache_dir, log)
    shell = build_launch_shell(
        game,
        plugin_source,
        cache_root,
        side=side,
        force_enable=force_enable,
        log=log,
        include_mtool_hijack=use_hijack or (resolved_mode != "mtool"),
    )
    log("启动壳：" + str(shell.root))

    direct_process: Optional[subprocess.Popen] = None
    pids: List[int] = []
    hook_fallback = False
    hook_error: Optional[str] = None
    hook_name: Optional[str] = None
    if resolved_mode == "mtool" and use_hijack:
        direct_process = _start_direct(shell)
        pids.append(int(direct_process.pid))
        hook_name = "hijack-dll"
        log("已通过游戏自带的 MTool 劫持文件直接启动（DualPaneUI + MTool 同时兼容）。")
        if open_mtool and tool_dir:
            ui = tool_dir / "MTool.exe"
            if not ui.is_file():
                ui = tool_dir / "nw.exe"
            if ui.is_file():
                time.sleep(0.8)
                if mtool_ui_running(tool_dir):
                    log("检测到 MTool 已在运行，沿用现有会话。")
                else:
                    _popen_detached([ui, tool_dir], tool_dir)
                    log("MTool 主程序已启动。")
        elif tool_dir and mtool_ui_running(tool_dir):
            log("检测到 MTool 已在运行，游戏会自动连上。")
    elif resolved_mode == "mtool":
        hook_name = hook_for(game, tool_dir).name  # type: ignore[arg-type]
        pids.append(
            _start_through_mtool(shell, game, tool_dir, log, open_mtool=open_mtool)  # type: ignore[arg-type]
        )
    else:
        direct_process = _start_direct(shell)
        pids.append(int(direct_process.pid))
        log("已直接启动游戏。")
    log("等待游戏加载并注入插件…")

    launch_ts = time.time()

    def aborted() -> bool:
        if direct_process is not None and direct_process.poll() is not None:
            return True
        if resolved_mode == "mtool" and not use_hijack and (time.time() - launch_ts) > 3.0:
            if not shell.status_file.is_file() and not shell_in_use(shell.root):
                return True
        return False

    try:
        status = wait_for_status(shell, timeout=max(5.0, timeout), log=log, abort_check=aborted)
    except LaunchError as exc:
        if mode == "auto" and resolved_mode == "mtool":
            hook_error = str(exc)
            hook_fallback = True
            hook_name = None
            log("MTool 钩子与当前游戏不兼容（进程提前退出），正在自动改用纯净直接启动…")
            if use_hijack:
                shell = build_launch_shell(
                    game,
                    plugin_source,
                    cache_root,
                    side=side,
                    force_enable=force_enable,
                    log=log,
                    include_mtool_hijack=False,
                )
            elif shell.status_file.exists():
                try:
                    shell.status_file.unlink()
                except OSError:
                    pass
            resolved_mode = "direct"
            direct_process = _start_direct(shell)
            pids = [int(direct_process.pid)]
            launch_ts = time.time()
            status = wait_for_status(shell, timeout=max(5.0, timeout), log=log, abort_check=aborted)
        else:
            raise

    result: Dict[str, Any] = {
        "ok": bool(status.get("ok")),
        "mode": resolved_mode,
        "open_mtool": bool(open_mtool and resolved_mode == "mtool"),
        "hook_fallback": hook_fallback,
        "hook_error": hook_error,
        "game": game.to_dict(),
        "mtool_tool_dir": str(tool_dir) if tool_dir else None,
        "hook": hook_name,
        "shell": str(shell.root),
        "plugin": str(plugin_path),
        "plugin_version": PLUGIN_VERSION,
        "pids": pids,
        "status": status,
        "error": None,
        "timestamp": time.time(),
    }
    if status.get("ok"):
        log("启动成功：" + _status_messages(status))
    else:
        reason = status.get("reason") or "没有收到布局激活状态"
        log("启动器已拉起游戏，但注入未确认：" + str(reason))
    return result


def write_result_file(path: str | Path, data: Dict[str, Any]) -> None:
    try:
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        _safe_print("写入结果文件失败：" + str(exc))


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------


def default_config_path() -> Path:
    env_path = os.environ.get("DUALPANEUI_CONFIG")
    if env_path:
        return Path(env_path).expanduser()
    return launcher_dir() / "dualpane-launcher.json"


def _config_writable(path: Path) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        test = path.parent / (".dpui-config-" + secrets.token_hex(3))
        test.write_text("", encoding="utf-8")
        test.unlink()
        return True
    except OSError:
        return False


def resolve_config_path(explicit: Optional[str | Path] = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    default = default_config_path()
    if _config_writable(default):
        return default.resolve()
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "DualPaneUI" / "launcher.json"
    return default


def load_settings(path: Path) -> Dict[str, Any]:
    settings = dict(DEFAULT_SETTINGS)
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        raw = None
    if isinstance(raw, dict):
        if isinstance(raw.get("last_game"), str):
            settings["last_game"] = raw["last_game"]
        recent = raw.get("recent_games")
        if isinstance(recent, list):
            settings["recent_games"] = [item for item in recent if isinstance(item, str)][:10]
        for key in ("mtool_dir", "cache_dir"):
            if isinstance(raw.get(key), str):
                settings[key] = raw[key]
        if raw.get("mode") in MODE_CHOICES:
            settings["mode"] = raw["mode"]
        if isinstance(raw.get("open_mtool"), bool):
            settings["open_mtool"] = raw["open_mtool"]
        if raw.get("side") in SIDE_CHOICES:
            settings["side"] = raw["side"]
        if isinstance(raw.get("force_enable"), bool):
            settings["force_enable"] = raw["force_enable"]
    return settings


def save_settings(path: Path, settings: Dict[str, Any]) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + "." + secrets.token_hex(3) + ".tmp")
        temp.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, path)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------


def _format_recent_label(path_text: str) -> str:
    try:
        p = Path(path_text)
        name = p.parent.name if p.parent.name else p.name
        return f"{name}   ({path_text})"
    except Exception:
        return path_text


def run_gui(initial_game: Optional[str], config_path: Optional[str]) -> int:
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except Exception as exc:
        _safe_print("Tkinter 不可用：" + str(exc))
        return 2

    settings_path = resolve_config_path(config_path)
    settings = load_settings(settings_path)
    recent: List[str] = list(settings.get("recent_games") or [])
    recent_label_to_path: Dict[str, str] = {}
    side_labels = [
        ("跟随游戏内记忆（推荐）", "remember"),
        ("右侧", "right"),
        ("左侧", "left"),
        ("上方", "top"),
        ("下方", "bottom"),
    ]
    side_label_to_value = {label: value for label, value in side_labels}
    side_value_to_label = {value: label for label, value in side_labels}

    mode_labels = [
        ("自动（有 MTool 就静默挂钩，不弹窗口）", "auto"),
        ("仅直接启动（不挂 MTool 钩子）", "direct"),
        ("强制 MTool 模式（找不到则提示）", "mtool"),
    ]
    mode_label_to_value = {label: value for label, value in mode_labels}
    mode_value_to_label = {value: label for label, value in mode_labels}

    root = tk.Tk()
    root.title(f"RPG Maker DualPaneUI 启动器 v{LAUNCHER_VERSION}")
    root.geometry("700x410")
    root.minsize(620, 360)
    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass

    game_var = tk.StringVar()
    recent_var = tk.StringVar()
    mtool_var = tk.StringVar(value=str(settings.get("mtool_dir") or ""))
    mode_var = tk.StringVar(value=str(settings.get("mode") or "auto"))
    mode_label_var = tk.StringVar(
        value=mode_value_to_label.get(str(settings.get("mode") or "auto"), mode_labels[0][0])
    )
    open_mtool_var = tk.BooleanVar(value=bool(settings.get("open_mtool", False)))
    side_var = tk.StringVar(
        value=side_value_to_label.get(str(settings.get("side") or "remember"), side_labels[0][0])
    )
    force_var = tk.BooleanVar(value=bool(settings.get("force_enable", True)))
    detection_var = tk.StringVar(value="请选择游戏程序（Game.exe）或整个游戏文件夹")
    mtool_hint_var = tk.StringVar(
        value="可选：设置一次 MTool 目录即可静默挂钩（不弹窗）；不设置也能直接玩并调节底部空白"
    )
    status_var = tk.StringVar(value="就绪")
    current_game: Dict[str, Optional[GameInfo]] = {"info": None}
    launching = {"value": False}
    advanced_open = {"value": False}
    messages: "queue.Queue[Tuple[str, Any]]" = queue.Queue()

    main = ttk.Frame(root, padding=16)
    main.pack(fill="both", expand=True)

    title = ttk.Label(main, text="RPG Maker 双区 / 下移启动器", font=("Microsoft YaHei UI", 15, "bold"))
    title.pack(anchor="w")
    subtitle = ttk.Label(
        main,
        text="不改原游戏文件 · 默认只下移底部消息窗 · 有 MTool 时静默挂钩（不弹窗，随时打开可改）",
        foreground="#555555",
        wraplength=650,
    )
    subtitle.pack(anchor="w", pady=(2, 12))

    recent_row = ttk.Frame(main)
    recent_row.pack(fill="x", pady=(0, 6))
    ttk.Label(recent_row, text="最近游玩", width=9).pack(side="left")
    recent_combo = ttk.Combobox(recent_row, textvariable=recent_var, state="readonly")
    recent_combo.pack(side="left", fill="x", expand=True)

    game_row = ttk.Frame(main)
    game_row.pack(fill="x", pady=(0, 4))
    ttk.Label(game_row, text="游戏路径", width=9).pack(side="left")
    game_entry = ttk.Entry(game_row, textvariable=game_var)
    game_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
    browse_game_btn = ttk.Button(game_row, text="选程序…", width=9)
    browse_game_btn.pack(side="left", padx=(0, 4))
    browse_dir_btn = ttk.Button(game_row, text="选目录…", width=9)
    browse_dir_btn.pack(side="left")

    detection_label = ttk.Label(main, textvariable=detection_var, foreground="#555555", wraplength=650)
    detection_label.pack(anchor="w", pady=(4, 8))

    mtool_row = ttk.Frame(main)
    mtool_row.pack(fill="x", pady=(0, 3))
    ttk.Label(mtool_row, text="MTool 地址", width=9).pack(side="left")
    mtool_entry = ttk.Entry(mtool_row, textvariable=mtool_var)
    mtool_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
    browse_mtool_btn = ttk.Button(mtool_row, text="选择 MTool…", width=12)
    browse_mtool_btn.pack(side="left", padx=(0, 4))
    clear_mtool_btn = ttk.Button(mtool_row, text="清除", width=6)
    clear_mtool_btn.pack(side="left")

    mtool_hint_label = ttk.Label(main, textvariable=mtool_hint_var, foreground="#555555", wraplength=650)
    mtool_hint_label.pack(anchor="w", pady=(2, 10))

    action_row = ttk.Frame(main)
    action_row.pack(fill="x", pady=(4, 6))
    start_btn = ttk.Button(action_row, text="开始游戏", width=18)
    start_btn.pack(side="left")
    open_mtool_check = ttk.Checkbutton(
        action_row, text="同时打开 MTool 界面", variable=open_mtool_var
    )
    open_mtool_check.pack(side="left", padx=(14, 0))
    status_label = ttk.Label(action_row, textvariable=status_var, foreground="#444444")
    status_label.pack(side="left", padx=(14, 0))

    adv_bar = ttk.Frame(main)
    adv_bar.pack(fill="x", pady=(8, 0))
    adv_toggle_btn = ttk.Button(adv_bar, text="高级设置 ▸", width=14)
    adv_toggle_btn.pack(side="left")
    footer = ttk.Label(
        adv_bar,
        text="游戏内：鼠标移到底边展开控制条 · F10 下移/双区/原版 · F9 开关",
        foreground="#777777",
    )
    footer.pack(side="right")

    adv_frame = ttk.LabelFrame(main, text="高级设置与日志", padding=10)

    mode_row = ttk.Frame(adv_frame)
    mode_row.pack(fill="x", pady=(0, 6))
    ttk.Label(mode_row, text="启动方式", width=12).pack(side="left")
    mode_combo = ttk.Combobox(
        mode_row,
        textvariable=mode_label_var,
        values=[label for label, _ in mode_labels],
        state="readonly",
    )
    mode_combo.pack(side="left", fill="x", expand=True)

    side_row = ttk.Frame(adv_frame)
    side_row.pack(fill="x", pady=(0, 6))
    ttk.Label(side_row, text="双区停靠", width=12).pack(side="left")
    side_combo = ttk.Combobox(
        side_row,
        textvariable=side_var,
        values=[label for label, _ in side_labels],
        state="readonly",
        width=24,
    )
    side_combo.pack(side="left")
    force_check = ttk.Checkbutton(
        side_row,
        text="每次启动强制开启布局",
        variable=force_var,
    )
    force_check.pack(side="left", padx=(14, 0))
    clean_btn = ttk.Button(side_row, text="清理缓存", width=10)
    clean_btn.pack(side="right")

    log_text = tk.Text(adv_frame, height=8, wrap="word", state="disabled", font=("Consolas", 9))
    log_scroll = ttk.Scrollbar(adv_frame, orient="vertical", command=log_text.yview)
    log_text.configure(yscrollcommand=log_scroll.set)
    log_text.pack(side="left", fill="both", expand=True, pady=(6, 0))
    log_scroll.pack(side="right", fill="y", pady=(6, 0))

    def set_advanced_open(show: bool) -> None:
        if show == advanced_open["value"]:
            return
        advanced_open["value"] = show
        if show:
            adv_frame.pack(fill="both", expand=True, pady=(8, 0))
            adv_toggle_btn.configure(text="高级设置 ▾")
            root.geometry(f"{max(root.winfo_width(), 720)}x{max(root.winfo_height(), 660)}")
        else:
            adv_frame.pack_forget()
            adv_toggle_btn.configure(text="高级设置 ▸")
            root.geometry(f"{max(root.winfo_width(), 700)}x410")

    def fit_wrapped_labels(event: Any) -> None:
        if event.widget is not root:
            return
        wrap = max(320, int(event.width) - 48)
        for label in (subtitle, detection_label, mtool_hint_label):
            try:
                current = int(float(label.cget("wraplength") or 0))
                if current != wrap:
                    label.configure(wraplength=wrap)
            except Exception:
                pass

    root.bind("<Configure>", fit_wrapped_labels, add="+")

    def refresh_recent_combo() -> None:
        recent_label_to_path.clear()
        labels: List[str] = []
        for item in recent[:10]:
            label = _format_recent_label(item)
            if label in recent_label_to_path:
                label = item
            recent_label_to_path[label] = item
            labels.append(label)
        recent_combo.configure(values=labels)

    def append_log(message: str) -> None:
        log_text.configure(state="normal")
        log_text.insert("end", time.strftime("[%H:%M:%S] ") + message + "\n")
        log_text.see("end")
        log_text.configure(state="disabled")

    def persist() -> None:
        info = current_game["info"]
        data = dict(settings)
        data.update({
            "last_game": str(info.exe) if info else game_var.get().strip(),
            "recent_games": recent[:10],
            "mtool_dir": mtool_var.get().strip(),
            "mode": mode_var.get() if mode_var.get() in MODE_CHOICES else "auto",
            "open_mtool": bool(open_mtool_var.get()),
            "side": side_label_to_value.get(side_var.get(), "remember"),
            "force_enable": bool(force_var.get()),
        })
        if not save_settings(settings_path, data):
            append_log("注意：配置文件不可写，本次选项不会保存：" + str(settings_path))

    def set_start_enabled(enabled: bool) -> None:
        start_btn.configure(state="normal" if enabled and not launching["value"] else "disabled")

    def update_mtool_state(valid: bool, found_dir: Optional[Path] = None) -> None:
        if valid:
            shown = str(found_dir or mtool_var.get())
            mtool_hint_var.set("已检测到 MTool：启动时静默挂钩，不弹窗（随时打开 MTool 即可修改）")
            mtool_hint_label.configure(foreground="#1b7f3b")
            open_mtool_check.configure(state="normal")
            append_log("已检测到 MTool：" + shown)
        else:
            mtool_hint_var.set("可选：点击「选择 MTool…」选中根目录或 Tool 目录即可静默挂钩；不设置也能直接玩")
            mtool_hint_label.configure(foreground="#666666")
            open_mtool_check.configure(state="disabled")

    def load_game(path_text: str, remember: bool = False, show_error: bool = False) -> bool:
        text = str(path_text or "").strip().strip('"')
        if not text:
            return False
        try:
            info = inspect_game(text)
        except LaunchError as exc:
            current_game["info"] = None
            detection_var.set("无法识别：" + str(exc))
            detection_label.configure(foreground="#b00020")
            set_start_enabled(False)
            status_var.set("未识别")
            if show_error:
                messagebox.showwarning("未识别游戏", str(exc))
            return False

        current_game["info"] = info
        game_var.set(str(info.exe))
        if info.supported:
            extra = f"（{info.note}）" if info.note else ""
            detection_var.set(f"已支持：{info.name} · RPG Maker {info.engine}{extra}")
            detection_label.configure(foreground="#1b7f3b")
            set_start_enabled(True)
            status_var.set("就绪")
        else:
            detection_var.set(f"暂不支持：{info.name} · {info.note}")
            detection_label.configure(foreground="#b35c00")
            set_start_enabled(False)
            status_var.set("暂不支持")

        hint = mtool_var.get().strip() or str(settings.get("mtool_dir") or "")
        tool = find_mtool_tool_dir(info, hint) if info.supported else None
        if tool:
            mtool_var.set(str(tool))
            update_mtool_state(True, tool)
        else:
            update_mtool_state(False)

        if remember and info.supported:
            exe_text = str(info.exe)
            if exe_text in recent:
                recent.remove(exe_text)
            recent.insert(0, exe_text)
            del recent[10:]
            refresh_recent_combo()
            recent_var.set(_format_recent_label(exe_text))
            persist()
        return True

    def browse_game() -> None:
        path = filedialog.askopenfilename(
            title="选择 RPG Maker 游戏的启动程序（.exe）",
            filetypes=[("Windows 程序", "*.exe"), ("所有文件", "*.*")],
        )
        if path:
            load_game(path, remember=True, show_error=True)

    def browse_game_dir() -> None:
        folder = filedialog.askdirectory(title="选择 RPG Maker 游戏根目录文件夹")
        if folder:
            load_game(folder, remember=True, show_error=True)

    def recognize_from_entry() -> None:
        load_game(game_var.get(), remember=True, show_error=True)

    def on_recent_selected(_event: Any = None) -> None:
        label = recent_var.get().strip()
        target = recent_label_to_path.get(label, label)
        if target:
            load_game(target, remember=False, show_error=True)

    def browse_mtool() -> None:
        chosen = filedialog.askdirectory(title="选择 MTool 安装目录（根目录或 Tool 目录均可）")
        if not chosen:
            return
        tool = normalize_mtool_dir(chosen)
        if not tool:
            messagebox.showwarning(
                "MTool 目录无效",
                "没有在该目录中找到 MTool.exe 和 loaders/inject.exe。\n\n请选择 MTool 的根目录或其下的 Tool 目录。",
            )
            return
        mtool_var.set(str(tool))
        update_mtool_state(True, tool)
        persist()

    def clear_mtool() -> None:
        mtool_var.set("")
        settings["mtool_dir"] = ""
        update_mtool_state(False)
        persist()

    def enable_controls(flag: bool) -> None:
        state = "normal" if flag else "disabled"
        for widget in (browse_game_btn, browse_dir_btn, mtool_entry, browse_mtool_btn, clear_mtool_btn, clean_btn, mode_combo):
            widget.configure(state=state)
        info = current_game["info"]
        set_start_enabled(bool(flag and info and info.supported))

    def launch_worker(
        game_exe: str,
        mode: str,
        tool_path: Optional[str],
        open_mtool: bool,
        side: str,
        force_enable: bool,
        cache: Optional[str],
    ) -> None:
        try:
            result = launch_game(
                game_exe,
                mode=mode,
                mtool_dir=tool_path,
                open_mtool=open_mtool,
                side=side,
                force_enable=force_enable,
                cache_dir=cache,
                timeout=60.0,
                log=lambda message: messages.put(("log", message)),
            )
            messages.put(("done", result))
        except Exception as exc:  # noqa: BLE001 - shown in the GUI log
            messages.put(("fail", str(exc)))

    def start_launch() -> None:
        if launching["value"]:
            return
        info = current_game["info"]
        if not info or not info.supported:
            if game_var.get().strip():
                if not load_game(game_var.get(), remember=True, show_error=True):
                    return
                info = current_game["info"]
            if not info or not info.supported:
                messagebox.showwarning("无法启动", "请先选择一个已支持的 RPG Maker MV/MZ 游戏。")
                return
        mode = mode_var.get() if mode_var.get() in MODE_CHOICES else "auto"
        tool = normalize_mtool_dir(mtool_var.get())
        if mode == "mtool" and not tool:
            set_advanced_open(True)
            messagebox.showwarning("缺少 MTool", "强制 MTool 模式下请选择有效的 Tool 目录，或把启动方式改为“自动”。")
            return
        open_mtool = bool(open_mtool_var.get())
        side = side_label_to_value.get(side_var.get(), "remember")
        force = bool(force_var.get())
        persist()
        launching["value"] = True
        enable_controls(False)
        status_var.set("正在启动游戏…")
        append_log("—" * 10 + f" 启动 {info.name}（mode={mode}, open_mtool={open_mtool}）")
        thread = threading.Thread(
            target=launch_worker,
            args=(
                str(info.exe),
                mode,
                str(tool) if tool and mode in ("auto", "mtool") else None,
                open_mtool,
                side,
                force,
                str(settings.get("cache_dir") or "") or None,
            ),
            daemon=True,
        )
        thread.start()

    def clean_cache() -> None:
        info = current_game["info"]
        roots = known_cache_roots(settings, info)
        if not roots:
            append_log("没有发现可清理的启动缓存。")
            messagebox.showinfo("清理启动缓存", "没有发现可清理的启动缓存。")
            return
        total_removed = 0
        total_skipped = 0
        for cache_root in roots:
            removed, skipped = cleanup_shells(
                cache_root, log=lambda message: append_log(message)
            )
            total_removed += removed
            total_skipped += skipped
            append_log(f"缓存 {cache_root}：已清理 {removed}，跳过 {skipped}")
        messagebox.showinfo(
            "清理启动缓存",
            f"已清理 {total_removed} 个启动壳。\n跳过运行中的启动壳：{total_skipped}。",
        )

    def poll_messages() -> None:
        try:
            while True:
                kind, payload = messages.get_nowait()
                if kind == "log":
                    append_log(str(payload))
                elif kind == "done":
                    launching["value"] = False
                    enable_controls(True)
                    result = payload
                    if result.get("ok"):
                        status = result.get("status") or {}
                        layout = status.get("layout") or {}
                        mode_name = layout.get("mode") or layout.get("layoutMode") or ""
                        if result.get("hook_fallback"):
                            hook_note = " · 钩子不兼容，已自动直启"
                        elif result.get("hook"):
                            hook_note = " · 已挂 MTool 钩子"
                        else:
                            hook_note = ""
                        status_var.set("已启动：" + (MODE_LABELS.get(mode_name, mode_name) or "生效") + hook_note)
                        append_log("完成：" + _status_messages(status))
                    else:
                        reason = (result.get("status") or {}).get("reason") or "未收到布局激活状态"
                        status_var.set("未确认激活（见日志）")
                        set_advanced_open(True)
                        append_log("注入未确认：" + str(reason))
                        messagebox.showwarning(
                            "注入未确认",
                            "游戏已拉起，但未确认布局已激活。\n\n" + str(reason),
                        )
                elif kind == "fail":
                    launching["value"] = False
                    enable_controls(True)
                    status_var.set("启动失败（见日志）")
                    set_advanced_open(True)
                    append_log("失败：" + str(payload))
                    messagebox.showerror("启动失败", str(payload))
        except queue.Empty:
            pass
        root.after(100, poll_messages)

    def on_mode_label_selected(_event: Any = None) -> None:
        val = mode_label_to_value.get(mode_label_var.get(), "auto")
        mode_var.set(val)
        persist()

    def on_close() -> None:
        if launching["value"]:
            if not messagebox.askyesno("仍在启动", "游戏仍在启动中，确定退出吗？"):
                return
        persist()
        root.destroy()

    browse_game_btn.configure(command=browse_game)
    browse_dir_btn.configure(command=browse_game_dir)
    browse_mtool_btn.configure(command=browse_mtool)
    clear_mtool_btn.configure(command=clear_mtool)
    start_btn.configure(command=start_launch)
    clean_btn.configure(command=clean_cache)
    adv_toggle_btn.configure(command=lambda: set_advanced_open(not advanced_open["value"]))
    recent_combo.bind("<<ComboboxSelected>>", on_recent_selected)
    game_entry.bind("<Return>", lambda _event: recognize_from_entry())
    game_entry.bind("<FocusOut>", lambda _event: load_game(game_var.get(), remember=False, show_error=False))
    mode_combo.bind("<<ComboboxSelected>>", on_mode_label_selected)
    side_combo.bind("<<ComboboxSelected>>", lambda _event: persist())
    open_mtool_check.configure(command=persist)
    force_check.configure(command=persist)
    mtool_entry.bind("<FocusOut>", lambda _event: _refresh_mtool_from_entry())
    root.protocol("WM_DELETE_WINDOW", on_close)

    def _refresh_mtool_from_entry() -> None:
        text = mtool_var.get().strip()
        if not text:
            if current_game["info"]:
                update_mtool_state(False)
            return
        tool = normalize_mtool_dir(text)
        if tool:
            if text != str(tool):
                mtool_var.set(str(tool))
            update_mtool_state(True, tool)
        else:
            update_mtool_state(False)

    append_log(f"启动器 v{LAUNCHER_VERSION} · 插件 v{PLUGIN_VERSION} · 配置：{settings_path}")
    set_start_enabled(False)
    if not recent and settings.get("last_game"):
        recent.append(str(settings["last_game"]))
    refresh_recent_combo()

    if initial_game:
        root.after(50, lambda: load_game(initial_game, remember=True, show_error=True))
    elif settings.get("last_game"):
        root.after(50, lambda: load_game(str(settings["last_game"]), remember=False, show_error=False))
    elif mtool_var.get().strip():
        tool = normalize_mtool_dir(mtool_var.get())
        if tool:
            mtool_var.set(str(tool))
            update_mtool_state(True, tool)

    poll_messages()
    root.mainloop()
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description="RPG Maker MV/MZ DualPaneUI 独立启动器（运行时注入，不改游戏文件）",
    )
    parser.add_argument("game", nargs="?", help="Game.exe 或其所在文件夹（拖入 exe 时也可用）")
    parser.add_argument("--game", dest="game_option", help="Game.exe 路径（与位置参数二选一）")
    parser.add_argument("--headless", action="store_true", help="无界面运行，结果写 --result-file")
    parser.add_argument("--mode", choices=MODE_CHOICES, default=None, help="auto/mtool/direct；auto 优先静默挂载 MTool 钩子（不弹主界面）")
    parser.add_argument("--open-mtool", action="store_true", help="挂载 MTool 钩子的同时启动 MTool 主界面")
    parser.add_argument("--mtool-dir", default=None, help="MTool Tool 目录、MTool 根目录或 MTool.exe")
    parser.add_argument("--side", choices=SIDE_CHOICES, default=None, help="双区默认停靠；remember 为跟随游戏记忆")
    parser.add_argument("--no-force-enable", action="store_true", help="不覆盖游戏里上次关闭的状态")
    parser.add_argument("--cache-dir", default=None, help="启动缓存目录（默认自动选择，同盘时用硬链接）")
    parser.add_argument("--config", default=None, help="配置文件路径")
    parser.add_argument("--timeout", type=float, default=60.0, help="等待注入状态秒数（默认 60）")
    parser.add_argument("--result-file", default=None, help="无界面模式把结果 JSON 写到该文件")
    parser.add_argument("--clean-cache", action="store_true", help="清理已知缓存目录中的启动壳")
    parser.add_argument("--version", action="store_true", help="显示版本")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.version:
        _safe_print(f"{APP_NAME} launcher {LAUNCHER_VERSION}, plugin {PLUGIN_VERSION}")
        return 0

    game_arg = args.game_option or args.game
    settings = load_settings(resolve_config_path(args.config))

    if args.clean_cache:
        roots = known_cache_roots(settings, None)
        if args.cache_dir:
            explicit_root = Path(args.cache_dir).expanduser()
            if explicit_root.is_dir() and explicit_root.resolve() not in [root.resolve() for root in roots]:
                roots.insert(0, explicit_root.resolve())
        removed_total = 0
        for cache_root in roots:
            removed, skipped = cleanup_shells(cache_root, log=_safe_print)
            removed_total += removed
            _safe_print(f"{cache_root}: removed={removed}, skipped={skipped}")
        _safe_print(f"total removed={removed_total}")
        return 0

    if args.headless:
        if not game_arg:
            _safe_print("错误：--headless 需要 --game 或位置参数")
            return 2
        mode = args.mode or settings.get("mode") or "auto"
        open_mtool = bool(args.open_mtool or settings.get("open_mtool", False))
        tool_hint = args.mtool_dir or settings.get("mtool_dir") or None
        side = args.side or settings.get("side") or "remember"
        force_enable = not args.no_force_enable
        cache_dir = args.cache_dir or settings.get("cache_dir") or None
        try:
            result = launch_game(
                game_arg,
                mode=mode,
                mtool_dir=tool_hint,
                open_mtool=open_mtool,
                side=side,
                force_enable=force_enable,
                cache_dir=cache_dir,
                timeout=args.timeout,
                log=lambda message: _safe_print("[DualPaneUI] " + message),
            )
        except Exception as exc:  # noqa: BLE001 - returned in the result file
            result = {
                "ok": False,
                "mode": mode,
                "error": str(exc),
                "status": None,
                "plugin_version": PLUGIN_VERSION,
                "timestamp": time.time(),
            }
        if args.result_file:
            write_result_file(args.result_file, result)
        return 0 if result.get("ok") else 1

    return run_gui(game_arg, args.config)


if __name__ == "__main__":
    raise SystemExit(main())
