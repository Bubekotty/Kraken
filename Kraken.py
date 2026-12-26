import asyncio
import ctypes
import json
import math
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

import customtkinter as ctk
import pyautogui
import pygetwindow as gw
from lcu_driver import Connector


def resource_path(relative_path):
    base = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return str(Path(base) / relative_path)


CHAMP_NAME_TO_ID = {}
CHAMP_NAMES_DISPLAY = ["Bravery"]
try:
    ver_url = "https://ddragon.leagueoflegends.com/api/versions.json"
    latest_version = json.loads(urllib.request.urlopen(ver_url).read().decode())[0]
    champ_data = json.loads(
        urllib.request.urlopen(
            f"https://ddragon.leagueoflegends.com/cdn/{latest_version}/data/en_US/champion.json"
        )
        .read()
        .decode()
    )['data']

    CHAMP_NAME_TO_ID = {}
    CHAMP_NAMES_DISPLAY = ["Bravery"]
    for name, info in champ_data.items():
        clean = info['name'].lower().replace(" ", "").replace("'", "").replace(".", "")
        CHAMP_NAME_TO_ID[clean] = int(info['key'])
        CHAMP_NAMES_DISPLAY.append(info['name'])
    CHAMP_NAMES_DISPLAY.sort()
    db_status = "Database loaded!"
except Exception:
    db_status = "Error loading DB"

ROLES = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")
FLASH_SPELL_IDS = {4, 2202}
CONFIG_PATH = Path(os.getenv("APPDATA") or Path.home()) / "Kraken" / "config.json"

if sys.platform == "win32":
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    _user32.GetForegroundWindow.argtypes = []
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    _user32.GetWindow.restype = wintypes.HWND
    _user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.GetWindowLongW.restype = wintypes.LONG
    _user32.SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    _user32.SetWindowPos.restype = wintypes.BOOL
    _user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _user32.GetWindowTextLengthW.restype = ctypes.c_int
    _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowTextW.restype = ctypes.c_int
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetClassNameW.restype = ctypes.c_int
    _user32.IsWindow.argtypes = [wintypes.HWND]
    _user32.IsWindow.restype = wintypes.BOOL
    _user32.IsWindowVisible.argtypes = [wintypes.HWND]
    _user32.IsWindowVisible.restype = wintypes.BOOL
    _user32.IsIconic.argtypes = [wintypes.HWND]
    _user32.IsIconic.restype = wintypes.BOOL
    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.ShowWindow.restype = wintypes.BOOL
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype = wintypes.BOOL
    _user32.BringWindowToTop.argtypes = [wintypes.HWND]
    _user32.BringWindowToTop.restype = wintypes.BOOL
    _user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    _user32.GetAncestor.restype = wintypes.HWND
    _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    _user32.GetAsyncKeyState.restype = ctypes.c_short
    _user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    _user32.GetCursorPos.restype = wintypes.BOOL
    _user32.WindowFromPoint.argtypes = [wintypes.POINT]
    _user32.WindowFromPoint.restype = wintypes.HWND
    _user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
    _user32.EnumWindows.restype = wintypes.BOOL
    _user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.AttachThreadInput.argtypes = [
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.BOOL,
    ]
    _user32.AttachThreadInput.restype = wintypes.BOOL
    _user32.keybd_event.argtypes = [
        wintypes.BYTE,
        wintypes.BYTE,
        wintypes.DWORD,
        ctypes.c_size_t,
    ]
    _user32.keybd_event.restype = None
    _kernel32.GetCurrentThreadId.argtypes = []
    _kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    HWND_BOTTOM = wintypes.HWND(1)
    HWND_NOTOPMOST = wintypes.HWND(-2)
else:
    wintypes = None
    _user32 = None
    _kernel32 = None
    _WNDENUMPROC = None
    HWND_BOTTOM = None
    HWND_NOTOPMOST = None

SW_MINIMIZE = 6
SW_SHOWMINNOACTIVE = 7
SW_RESTORE = 9
GA_ROOT = 2
GW_HWNDPREV = 3
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
VK_LBUTTON = 0x01
VK_TAB = 0x09
VK_MENU = 0x12
VK_LWIN = 0x5B
VK_RWIN = 0x5C
KEYEVENTF_KEYUP = 0x0002

_SHELL_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW"}
_TASK_SWITCHER_CLASSES = {
    "MultitaskingViewFrame",
    "ForegroundStaging",
    "TaskSwitcherWnd",
}
_TASKBAR_CLASSES = {
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "TaskListThumbnailWnd",
    "NotifyIconOverflowWindow",
    "XamlExplorerHostIslandWindow",
    "TopLevelWindowForOverflowXamlIsland",
} | _TASK_SWITCHER_CLASSES
_TRANSIENT_SHELL_CLASSES = _TASKBAR_CLASSES | {"Windows.UI.Core.CoreWindow"}

_STOP_ANNOY_MINIMIZE = True
_STOP_ANNOY_DEBUG = False
_STOP_ANNOY_INTENT_WINDOW = 1.0


def load_config():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}, "D", False
    if not isinstance(data, dict):
        return {}, "D", False
    autofill = data.get("autofill", {})
    if not isinstance(autofill, dict):
        autofill = {}
    cleaned_autofill = {
        role: val.strip()
        for role, val in autofill.items()
        if role in ROLES and isinstance(val, str)
    }
    flash_key = data.get("flash_key", "D")
    if flash_key not in ("D", "F"):
        flash_key = "D"
    stop_annoy = data.get("stop_annoy", False)
    if not isinstance(stop_annoy, bool):
        stop_annoy = False
    return cleaned_autofill, flash_key, stop_annoy


def save_config(role_entries, flash_key, stop_annoy=False):
    try:
        data = {}
        if CONFIG_PATH.exists():
            try:
                existing = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(existing, dict):
                    data = existing
            except (OSError, json.JSONDecodeError):
                pass
        data["autofill"] = {
            role: entry.get().strip()
            for role, entry in role_entries.items()
        }
        data["flash_key"] = flash_key if flash_key in ("D", "F") else "D"
        data["stop_annoy"] = bool(stop_annoy)
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as e:
        print(f"[WARNING] Beállítások mentése sikertelen: {e}")


def order_summoner_spells(spell_ids, flash_key="D"):
    s1, s2 = int(spell_ids[0]), int(spell_ids[1])
    if flash_key == "D" and s2 in FLASH_SPELL_IDS and s1 not in FLASH_SPELL_IDS:
        return s2, s1
    if flash_key == "F" and s1 in FLASH_SPELL_IDS and s2 not in FLASH_SPELL_IDS:
        return s2, s1
    return s1, s2


PICK_PRIORITIES = []
ROLE_PICK_PRIORITIES = {r: [] for r in ROLES}
PREFERRED_POSITIONS = set()
BAN_CHAMPION_ID = None
EXECUTED_LOCK_ACTIONS = set()
APPEAR_OFFLINE = False
AUTO_RUNES = False
AUTO_SPELLS = False
STOP_ANNOY = False
FLASH_KEY = "D"
BOT_RUNNING = False
IN_CHAMP_SELECT = False
BRAVERY_LOCKING = False
LOCK_TASK = None
LOCK_TARGET_CHAMP = None
LOCK_INITIAL_CHAMP = 0
LOCK_TARGET_CONFIRMED = False
LAST_LOCK_ACTION_ID = None
LAST_LOCK_POSITION = None

_annoy_thread_stop = threading.Event()
_last_external_hwnd = None
_bravery_restore_hwnd = None
_bravery_lol_hwnd = None
_bravery_lol_was_minimized = False
_last_annoy_attempt_ts = 0.0
_last_annoy_fail_warn_ts = 0.0
_last_annoy_err_warn_ts = 0.0
_cached_lol_hwnd = None
_last_lol_scan_ts = 0.0
_annoy_last_user_intent = 0.0
_annoy_user_allowed = False
_annoy_alt_tab_active = False
_annoy_was_iconic = False
_annoy_tracked_hwnd = None
_annoy_need_reinit = True
_annoy_backoff_until = 0.0

connector = Connector()
app_connection = None
app_loop = None
app_instance = None


def _get_window_text(hwnd):
    if not _user32 or not hwnd:
        return ""
    length = _user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    _user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def _get_window_class(hwnd):
    if not _user32 or not hwnd:
        return ""
    buf = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _get_root_hwnd(hwnd):
    if not _user32 or not hwnd:
        return hwnd
    return _user32.GetAncestor(hwnd, GA_ROOT) or hwnd


def _is_lol_client_hwnd(hwnd):
    if not _user32 or not hwnd:
        return False
    cls = _get_window_class(hwnd)
    if cls == "RiotWindowClass":
        return False
    return cls == "RCLIENT" and _get_window_text(hwnd) == "League of Legends"


def _is_valid_restore_hwnd(hwnd, lol_hwnd=None):
    if not _user32 or not hwnd or hwnd == lol_hwnd:
        return False
    if not _user32.IsWindow(hwnd) or not _user32.IsWindowVisible(hwnd):
        return False
    if _user32.IsIconic(hwnd):
        return False
    cls = _get_window_class(hwnd)
    if cls in _SHELL_CLASSES or cls in _TRANSIENT_SHELL_CLASSES:
        return False
    return not _is_lol_client_hwnd(hwnd)


def _is_window_topmost(hwnd):
    if not _user32 or not hwnd:
        return False
    return bool(_user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


def _is_window_above(target_hwnd, ref_hwnd):
    """True, ha target_hwnd a Z-orderben ref_hwnd felett (előtte) van."""
    if not _user32 or not target_hwnd or not ref_hwnd or target_hwnd == ref_hwnd:
        return False
    visited = set()
    h = _user32.GetWindow(ref_hwnd, GW_HWNDPREV)
    while h and h not in visited and len(visited) < 512:
        if h == target_hwnd:
            return True
        visited.add(h)
        h = _user32.GetWindow(h, GW_HWNDPREV)
    return False


def _find_lol_client_hwnd():
    global _cached_lol_hwnd, _last_lol_scan_ts
    if not _user32:
        return None
    if _cached_lol_hwnd and _user32.IsWindow(_cached_lol_hwnd) and _is_lol_client_hwnd(_cached_lol_hwnd):
        if _user32.IsWindowVisible(_cached_lol_hwnd):
            return _cached_lol_hwnd
    now = time.monotonic()
    if _cached_lol_hwnd and _user32.IsWindow(_cached_lol_hwnd) and (now - _last_lol_scan_ts < 0.5):
        return _cached_lol_hwnd if _is_lol_client_hwnd(_cached_lol_hwnd) else None
    _last_lol_scan_ts = now
    found_visible = None
    found_any = None

    @_WNDENUMPROC
    def _enum_cb(hwnd, _lparam):
        nonlocal found_visible, found_any
        if _is_lol_client_hwnd(hwnd):
            if _user32.IsWindowVisible(hwnd):
                found_visible = hwnd
                return False
            if found_any is None:
                found_any = hwnd
        return True

    _user32.EnumWindows(_enum_cb, 0)
    _cached_lol_hwnd = found_visible or found_any
    return _cached_lol_hwnd


def _reset_annoy_state():
    global _last_annoy_attempt_ts, _annoy_last_user_intent, _annoy_user_allowed
    global _annoy_alt_tab_active, _annoy_was_iconic, _annoy_tracked_hwnd
    global _annoy_need_reinit, _annoy_backoff_until
    _last_annoy_attempt_ts = 0.0
    _annoy_last_user_intent = 0.0
    _annoy_user_allowed = False
    _annoy_alt_tab_active = False
    _annoy_was_iconic = False
    _annoy_tracked_hwnd = None
    _annoy_need_reinit = True
    _annoy_backoff_until = 0.0


def _attach_and_focus(target_hwnd, fg_hwnd=None, use_alt_trick=False):
    if not _user32 or not _kernel32 or not target_hwnd or not _user32.IsWindow(target_hwnd):
        return False
    if fg_hwnd is None:
        fg_hwnd = _user32.GetForegroundWindow()
    cur_tid = _kernel32.GetCurrentThreadId()
    fg_tid = _user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
    tgt_tid = _user32.GetWindowThreadProcessId(target_hwnd, None)
    attached_fg = False
    attached_tgt = False
    try:
        if fg_tid and fg_tid != cur_tid:
            attached_fg = bool(_user32.AttachThreadInput(cur_tid, fg_tid, True))
        if tgt_tid and tgt_tid != cur_tid and tgt_tid != fg_tid:
            attached_tgt = bool(_user32.AttachThreadInput(cur_tid, tgt_tid, True))
        if use_alt_trick:
            _user32.keybd_event(VK_MENU, 0, 0, 0)
            try:
                _user32.BringWindowToTop(target_hwnd)
                _user32.SetForegroundWindow(target_hwnd)
            finally:
                _user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
        else:
            _user32.BringWindowToTop(target_hwnd)
            _user32.SetForegroundWindow(target_hwnd)
    finally:
        if attached_tgt:
            _user32.AttachThreadInput(cur_tid, tgt_tid, False)
        if attached_fg:
            _user32.AttachThreadInput(cur_tid, fg_tid, False)
    return _user32.GetForegroundWindow() == target_hwnd


def _suppress_lol_focus(prev_hwnd, lol_hwnd, was_fg=None, minimize=None):
    global _last_annoy_fail_warn_ts
    if not _user32 or not lol_hwnd or not _user32.IsWindow(lol_hwnd):
        return False
    if minimize is None:
        minimize = _STOP_ANNOY_MINIMIZE
    if was_fg is None:
        was_fg = _get_root_hwnd(_user32.GetForegroundWindow()) == lol_hwnd

    if _is_window_topmost(lol_hwnd):
        _user32.SetWindowPos(
            lol_hwnd,
            HWND_NOTOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )

    if was_fg and _is_valid_restore_hwnd(prev_hwnd, lol_hwnd):
        if not _attach_and_focus(prev_hwnd, fg_hwnd=lol_hwnd, use_alt_trick=False):
            _attach_and_focus(prev_hwnd, fg_hwnd=lol_hwnd, use_alt_trick=True)

    if minimize:
        _user32.ShowWindow(lol_hwnd, SW_SHOWMINNOACTIVE)
        pushed = bool(_user32.IsIconic(lol_hwnd))
    else:
        pushed = bool(
            _user32.SetWindowPos(
                lol_hwnd,
                HWND_BOTTOM,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            )
        )

    if not pushed and _user32.IsWindow(lol_hwnd) and not _user32.IsIconic(lol_hwnd):
        now = time.monotonic()
        if now - _last_annoy_fail_warn_ts > 10.0:
            _last_annoy_fail_warn_ts = now
            print(
                "[WARNING] Stop Annoy nem tudta háttérbe tenni a LoL klienst "
                "(ha a kliens rendszergazdaként fut, indítsd a Krakent is rendszergazdaként)."
            )
        return False
    return True


def _stop_annoy_step():
    global _last_external_hwnd, _last_annoy_attempt_ts
    global _annoy_last_user_intent, _annoy_user_allowed, _annoy_alt_tab_active
    global _annoy_was_iconic, _annoy_tracked_hwnd, _annoy_need_reinit
    global _annoy_backoff_until

    if not _user32 or not STOP_ANNOY:
        _annoy_need_reinit = True
        return
    if BRAVERY_LOCKING:
        _annoy_user_allowed = False
        _annoy_tracked_hwnd = None
        return

    now = time.monotonic()
    fg_raw = _user32.GetForegroundWindow()
    fg_hwnd = _get_root_hwnd(fg_raw) if fg_raw else None
    fg_class = _get_window_class(fg_hwnd) if fg_hwnd else ""

    if fg_hwnd and _is_valid_restore_hwnd(fg_hwnd):
        _last_external_hwnd = fg_hwnd

    lol_hwnd = _find_lol_client_hwnd()
    if not lol_hwnd:
        _annoy_tracked_hwnd = None
        _annoy_user_allowed = False
        return

    if _user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
        pt = wintypes.POINT()
        if _user32.GetCursorPos(ctypes.byref(pt)):
            hit = _user32.WindowFromPoint(pt)
            if hit:
                root = _get_root_hwnd(hit)
                if root == lol_hwnd or _get_window_class(root) in _TASKBAR_CLASSES:
                    _annoy_last_user_intent = now

    alt_down = bool(_user32.GetAsyncKeyState(VK_MENU) & 0x8000)
    tab_down = bool(_user32.GetAsyncKeyState(VK_TAB) & 0x8000)
    win_down = bool(
        (_user32.GetAsyncKeyState(VK_LWIN) & 0x8000)
        or (_user32.GetAsyncKeyState(VK_RWIN) & 0x8000)
    )
    if (alt_down and tab_down) or (win_down and tab_down) or (fg_class in _TASK_SWITCHER_CLASSES):
        _annoy_alt_tab_active = True
        _annoy_last_user_intent = now
    elif _annoy_alt_tab_active:
        if alt_down or win_down:
            _annoy_last_user_intent = now
        else:
            _annoy_alt_tab_active = False
            _annoy_last_user_intent = now

    is_iconic = bool(_user32.IsIconic(lol_hwnd))
    is_visible = bool(_user32.IsWindowVisible(lol_hwnd))
    is_topmost = _is_window_topmost(lol_hwnd)
    is_fg = bool(fg_hwnd and fg_hwnd == lol_hwnd)
    fg_is_shell = fg_class in _SHELL_CLASSES or fg_class in _TRANSIENT_SHELL_CLASSES
    above_fg = (
        not is_iconic
        and is_visible
        and bool(fg_hwnd)
        and fg_hwnd != lol_hwnd
        and not fg_is_shell
        and _is_window_above(lol_hwnd, fg_hwnd)
    )

    if _annoy_need_reinit:
        _annoy_need_reinit = False
        _annoy_tracked_hwnd = lol_hwnd
        _annoy_was_iconic = is_iconic
        _annoy_user_allowed = is_fg
        return

    if _annoy_tracked_hwnd != lol_hwnd:
        _annoy_tracked_hwnd = lol_hwnd
        _annoy_was_iconic = is_iconic

    restored_from_min = _annoy_was_iconic and not is_iconic
    intent_recent = (now - _annoy_last_user_intent) < _STOP_ANNOY_INTENT_WINDOW

    if _annoy_user_allowed:
        if is_iconic or (not is_fg and fg_class not in _TRANSIENT_SHELL_CLASSES):
            _annoy_user_allowed = False
    elif (is_fg or above_fg or restored_from_min) and intent_recent:
        _annoy_user_allowed = True

    popped_by_self = (
        not _annoy_user_allowed
        and not is_iconic
        and is_visible
        and (is_fg or above_fg or is_topmost or restored_from_min)
    )

    if popped_by_self:
        if now >= _annoy_backoff_until and (now - _last_annoy_attempt_ts) >= 0.15:
            _last_annoy_attempt_ts = now
            if _STOP_ANNOY_DEBUG:
                intent_age = now - _annoy_last_user_intent
                print(
                    f"[DEBUG] Stop Annoy POP: fg={fg_hwnd}({fg_class}) "
                    f"is_fg={is_fg} above_fg={above_fg} topmost={is_topmost} "
                    f"restored={restored_from_min} intent_age={intent_age:.2f}s"
                )
            ok = _suppress_lol_focus(_last_external_hwnd, lol_hwnd, was_fg=is_fg)
            if ok:
                _annoy_backoff_until = 0.0
            else:
                _annoy_backoff_until = now + 1.0
            is_iconic = bool(_user32.IsIconic(lol_hwnd))
    elif not is_fg:
        _annoy_backoff_until = 0.0

    _annoy_was_iconic = is_iconic


def _stop_annoy_loop():
    global _last_annoy_err_warn_ts
    if not _user32:
        return
    while not _annoy_thread_stop.is_set():
        try:
            _stop_annoy_step()
        except Exception as e:
            now = time.monotonic()
            if now - _last_annoy_err_warn_ts > 10.0:
                _last_annoy_err_warn_ts = now
                print(f"[WARNING] Stop Annoy hiba: {e}")
        _annoy_thread_stop.wait(0.04)


def _find_lol_client_window():
    lol_windows = gw.getWindowsWithTitle('League of Legends')
    for win in lol_windows:
        hwnd = getattr(win, '_hWnd', None)
        if _user32 and hwnd:
            if _is_lol_client_hwnd(hwnd):
                return win
        elif win.title == 'League of Legends':
            return win
    return None


def _activate_lol_window(lol_win, sleep_after=0.15):
    hwnd = getattr(lol_win, '_hWnd', None)
    was_minimized = False
    if _user32 and hwnd:
        was_minimized = bool(_user32.IsIconic(hwnd))
        if was_minimized:
            _user32.ShowWindow(hwnd, SW_RESTORE)
            time.sleep(0.2)
    elif getattr(lol_win, 'isMinimized', False):
        was_minimized = True
        try:
            lol_win.restore()
        except Exception:
            pass
        time.sleep(0.2)
    try:
        lol_win.activate()
    except Exception:
        if _user32 and hwnd:
            _attach_and_focus(hwnd, use_alt_trick=False) or _attach_and_focus(
                hwnd, use_alt_trick=True
            )
    time.sleep(sleep_after)
    return hwnd, was_minimized


def _restore_after_bravery(lol_hwnd):
    if not _user32 or not STOP_ANNOY or not lol_hwnd:
        return
    target_hwnd = _bravery_restore_hwnd or _last_external_hwnd
    if _user32.IsWindow(lol_hwnd):
        was_fg = _get_root_hwnd(_user32.GetForegroundWindow()) == lol_hwnd
        if _bravery_lol_was_minimized:
            _suppress_lol_focus(target_hwnd, lol_hwnd, was_fg=was_fg, minimize=True)
        else:
            _suppress_lol_focus(target_hwnd, lol_hwnd, was_fg=was_fg)
    elif _is_valid_restore_hwnd(target_hwnd):
        _attach_and_focus(target_hwnd, use_alt_trick=False)


def parse_champ_id(text):
    raw = text.strip().lower()
    if not raw:
        return None
    if raw == 'bravery':
        return 0
    clean = raw.replace(" ", "").replace("'", "").replace(".", "")
    return CHAMP_NAME_TO_ID.get(clean, -1)


def update_preferred_positions(lobby_data):
    global PREFERRED_POSITIONS
    if not isinstance(lobby_data, dict):
        return
    local_member = lobby_data.get('localMember') or {}
    first_pos = (local_member.get('firstPositionPreference') or '').upper()
    second_pos = (local_member.get('secondPositionPreference') or '').upper()
    new_prefs = {p for p in (first_pos, second_pos) if p in ROLES}
    if new_prefs != PREFERRED_POSITIONS:
        PREFERRED_POSITIONS = new_prefs
        print(f"[INFO] Kiválasztott role-ok frissítve: {sorted(PREFERRED_POSITIONS)}")


async def fetch_lobby_preferences(connection):
    try:
        res = await connection.request('get', '/lol-lobby/v2/lobby')
        if res.status == 200:
            data = await res.json()
            update_preferred_positions(data)
    except Exception as e:
        print(f"[WARNING] Lobby role-ok lekérése sikertelen: {e}")


def set_champ_select_state(is_in_cs):
    global IN_CHAMP_SELECT
    if IN_CHAMP_SELECT != is_in_cs:
        IN_CHAMP_SELECT = is_in_cs
        if app_instance is not None:
            try:
                app_instance.after(0, lambda v=is_in_cs: app_instance.set_dodge_enabled(v))
            except Exception:
                pass


def notify_dodge_error(msg):
    if app_instance is not None:
        try:
            app_instance.after(0, lambda m=msg: app_instance.show_dodge_error(m))
        except Exception:
            pass


async def fetch_gameflow_phase(connection):
    try:
        res = await connection.request('get', '/lol-gameflow/v1/gameflow-phase')
        if res.status == 200:
            phase = await res.json()
            set_champ_select_state(phase == 'ChampSelect')
    except Exception as e:
        print(f"[WARNING] Gameflow fázis lekérése sikertelen: {e}")


DODGE_ENDPOINTS = (
    "/lol-lobby-team-builder/champ-select/v1/session/quit",
    "/lol-gameflow/v1/session/dodge",
)


async def _post_dodge_endpoint(connection, endpoint):
    res = await connection.request("post", endpoint)
    status = res.status
    body = await res.text()
    has_error = False
    if body.strip():
        try:
            parsed = json.loads(body)
            if isinstance(parsed, dict) and (parsed.get("errorCode") or parsed.get("error")):
                has_error = True
        except json.JSONDecodeError:
            pass
    return (status in (200, 204) and not has_error), status, body


async def _wait_left_champ_select(connection, timeout=1.5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        await asyncio.sleep(0.25)
        try:
            res = await connection.request("get", "/lol-gameflow/v1/gameflow-phase")
            if res.status == 200:
                phase = await res.json()
                if phase != "ChampSelect":
                    return True, phase
        except Exception:
            pass
    return False, "ChampSelect"


async def _log_dodge_help(connection):
    target_names = (
        "PostLolLobbyTeamBuilderChampSelectV1SessionQuit",
        "PostLolGameflowV1SessionDodge",
    )
    for url in ("/help?format=Full", "/help"):
        try:
            res = await connection.request("get", url)
            if res.status == 200:
                data = await res.json()
                funcs = data.get("functions", data) if isinstance(data, dict) else {}
                if isinstance(funcs, dict):
                    for name in target_names:
                        if name in funcs:
                            print(f"[DEBUG] {url} {name}: {funcs[name]}")
                    if url == "/help?format=Full":
                        return
        except Exception as e:
            print(f"[DEBUG] {url} lekérdezés hiba: {e}")


async def dodge_champ_select(connection):
    try:
        last_status = None
        any_accepted = False
        for endpoint in DODGE_ENDPOINTS:
            ok, status, body = await _post_dodge_endpoint(connection, endpoint)
            last_status = status
            print(f"[DEBUG] Dodge POST {endpoint} -> status={status}: {body}".rstrip())
            if ok:
                any_accepted = True
                left, phase = await _wait_left_champ_select(connection, timeout=1.5)
                if left:
                    print(f"[SUCCESS] Dodge sikeres ({endpoint}, új fázis={phase}).")
                    return
                print(f"[WARNING] {endpoint} elfogadva (status={status}), de még ChampSelect fázisban vagyunk.")

        await _log_dodge_help(connection)
        if any_accepted:
            notify_dodge_error("Kliens elfogadta, de maradt ChampSelect-ben (lásd konzol)")
        else:
            notify_dodge_error(f"Dodge sikertelen (HTTP {last_status}) — lásd konzol")
    except Exception as e:
        print(f"[ERROR] Dodge hiba: {e}")
        notify_dodge_error("Dodge hiba — lásd konzol")


def get_local_position(session, local_cell_id):
    for player in session.get('myTeam', []):
        if player.get('cellId') == local_cell_id:
            pos = (player.get('assignedPosition') or '').upper()
            return pos if pos in ROLES else "UNSELECTED"
    return "UNSELECTED"


def get_active_pick_priorities(position):
    pos_key = (position or "").upper()
    if pos_key in PREFERRED_POSITIONS:
        return PICK_PRIORITIES
    role_list = ROLE_PICK_PRIORITIES.get(pos_key) or []
    if role_list:
        return role_list
    return PICK_PRIORITIES


def stop_lock_task(from_gui=False):
    global LOCK_TASK, LOCK_TARGET_CHAMP, LOCK_INITIAL_CHAMP, LOCK_TARGET_CONFIRMED
    LOCK_TARGET_CHAMP = None
    LOCK_INITIAL_CHAMP = 0
    LOCK_TARGET_CONFIRMED = False
    task = LOCK_TASK
    LOCK_TASK = None
    if task and not task.done():
        try:
            if from_gui and app_loop and app_loop.is_running():
                app_loop.call_soon_threadsafe(task.cancel)
            else:
                task.cancel()
        except RuntimeError:
            pass


def click_bravery_button():
    global _bravery_restore_hwnd, _bravery_lol_hwnd, _bravery_lol_was_minimized
    if not BOT_RUNNING:
        return False
    lol_win = _find_lol_client_window()
    if not lol_win:
        print("[ERROR] League of Legends window not found!")
        return False
    if _user32:
        cur_fg = _get_root_hwnd(_user32.GetForegroundWindow())
        if _is_valid_restore_hwnd(cur_fg):
            _bravery_restore_hwnd = cur_fg
    hwnd, was_min = _activate_lol_window(lol_win, sleep_after=0.15)
    if hwnd:
        _bravery_lol_hwnd = hwnd
    if was_min:
        _bravery_lol_was_minimized = True
    if not BOT_RUNNING:
        return False
    original_x, original_y = pyautogui.position()
    bravery_x = lol_win.left + int(lol_win.width * 0.294)
    bravery_y = lol_win.top + int(lol_win.height * 0.235)
    pyautogui.click(bravery_x, bravery_y)
    print("[MACRO] Clicked on Bravery!")
    pyautogui.moveTo(original_x, original_y)
    return True


def click_lock_in_button():
    global _bravery_lol_hwnd, _bravery_lol_was_minimized
    if not BOT_RUNNING:
        return
    lol_win = _find_lol_client_window()
    if not lol_win:
        return
    hwnd, was_min = _activate_lol_window(lol_win, sleep_after=0.1)
    if hwnd:
        _bravery_lol_hwnd = hwnd
    if was_min:
        _bravery_lol_was_minimized = True
    if not BOT_RUNNING:
        return
    original_x, original_y = pyautogui.position()
    lock_x = lol_win.left + int(lol_win.width * 0.50)
    lock_y = lol_win.top + int(lol_win.height * 0.85)
    pyautogui.click(lock_x, lock_y)
    print("[MACRO] Fallback: Clicked on Lock-in button!")
    pyautogui.moveTo(original_x, original_y)


async def get_action_by_id(connection, action_id):
    res = await connection.request('get', '/lol-champ-select/v1/session')
    if res.status != 200:
        return None
    session = await res.json()
    for group in session.get('actions', []):
        for act in group:
            if act.get('id') == action_id:
                return act
    return None


async def lock_in_bravery(connection, action_id):
    global BRAVERY_LOCKING, _bravery_restore_hwnd, _bravery_lol_hwnd, _bravery_lol_was_minimized
    BRAVERY_LOCKING = True
    _bravery_restore_hwnd = _last_external_hwnd
    _bravery_lol_hwnd = None
    _bravery_lol_was_minimized = False
    try:
        before = await get_action_by_id(connection, action_id)
        print(f"[DEBUG] Bravery lock-in előtt (id={action_id}): {before}")
        if before is None:
            print(f"[ERROR] Nem található az action (id={action_id}) a sessionben.")
            return False
        if before.get('completed'):
            return True

        prev_cid = before.get('championId', 0)
        if prev_cid >= 0:
            loop = asyncio.get_running_loop()
            clicked = await loop.run_in_executor(None, click_bravery_button)
            if not clicked:
                return False

            for _ in range(15):
                await asyncio.sleep(0.1)
                if not BOT_RUNNING:
                    return False
                cur = await get_action_by_id(connection, action_id)
                if cur and cur.get('completed'):
                    return True
                cur_cid = cur.get('championId', 0) if cur else 0
                if cur_cid != 0 and cur_cid != prev_cid:
                    before = cur
                    break
            else:
                before = await get_action_by_id(connection, action_id) or before

        cid = before.get('championId', 0)
        print(f"[DEBUG] Bravery kattintás utáni állapot: {before} (championId={cid})")

        if prev_cid > 0 and cid == prev_cid:
            print(
                f"[ERROR] A Bravery kattintás nem váltotta le a korábban kijelölt hőst ({prev_cid}); véglegesítés megszakítva."
            )
            return False

        if cid != 0:
            res = await connection.request(
                'patch',
                f"/lol-champ-select/v1/session/actions/{action_id}",
                json={'championId': cid, 'completed': True},
            )
            err = '' if res.status in (200, 204) else await res.text()
            print(f"[DEBUG] Bravery PATCH -> status={res.status} {err}".rstrip())
            await asyncio.sleep(0.4)
            after = await get_action_by_id(connection, action_id)
            if after and after.get('completed'):
                print(f"[SUCCESS] Bravery véglegesítve (PATCH): champ={after.get('championId')}")
                return True

        print("[WARNING] Bravery POST /complete próba...")
        res2 = await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")
        err2 = '' if res2.status in (200, 204) else await res2.text()
        print(f"[DEBUG] Bravery POST /complete -> status={res2.status} {err2}".rstrip())
        await asyncio.sleep(0.4)
        after2 = await get_action_by_id(connection, action_id)
        if after2 and after2.get('completed'):
            print(f"[SUCCESS] Bravery véglegesítve (POST /complete): champ={after2.get('championId')}")
            return True

        print(f"[WARNING] Bravery API véglegesítés sikertelen ({after2}), UI fallback...")
        if BOT_RUNNING:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, click_lock_in_button)
        return False
    finally:
        try:
            _restore_after_bravery(_bravery_lol_hwnd)
        except Exception as e:
            print(f"[WARNING] Stop Annoy visszaállítás hiba: {e}")
        _bravery_lol_hwnd = None
        _bravery_restore_hwnd = None
        _bravery_lol_was_minimized = False
        BRAVERY_LOCKING = False


async def lock_in_champion(connection, action_id, champion_id):
    before = await get_action_by_id(connection, action_id)
    print(f"[DEBUG] Lock-in előtt (id={action_id}): {before}")
    if before is None:
        print(f"[ERROR] Nem található az action (id={action_id}) a sessionben.")
        return False
    if before.get('completed'):
        return True
    if not before.get('isInProgress'):
        print(f"[WARNING] Az action (id={action_id}) nincs folyamatban (isInProgress=False).")

    if before.get('championId') != champion_id:
        hover_res = await connection.request(
            'patch',
            f"/lol-champ-select/v1/session/actions/{action_id}",
            json={'championId': champion_id},
        )
        print(f"[DEBUG] Pre-lock hover PATCH -> status={hover_res.status}")
        await asyncio.sleep(0.15)

    res = await connection.request(
        'patch',
        f"/lol-champ-select/v1/session/actions/{action_id}",
        json={'championId': champion_id, 'completed': True},
    )
    err = '' if res.status in (200, 204) else await res.text()
    print(f"[DEBUG] Lock-in PATCH -> status={res.status} {err}".rstrip())
    await asyncio.sleep(0.4)
    after = await get_action_by_id(connection, action_id)
    if after and after.get('completed'):
        print(f"[SUCCESS] Lock-in megerősítve (PATCH): champ={after.get('championId')}")
        return True

    print(f"[WARNING] PATCH után sem completed: {after} | POST /complete próba...")
    res2 = await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")
    err2 = '' if res2.status in (200, 204) else await res2.text()
    print(f"[DEBUG] Lock-in POST /complete -> status={res2.status} {err2}".rstrip())
    await asyncio.sleep(0.4)
    after2 = await get_action_by_id(connection, action_id)
    if after2 and after2.get('completed'):
        print(f"[SUCCESS] Lock-in megerősítve (POST /complete): champ={after2.get('championId')}")
        return True

    print(f"[ERROR] Lock-in sikertelen, állapot: {after2}")
    return False


async def apply_recommended_setup(connection, champion_id, position, apply_runes, apply_spells):
    try:
        print(f"[INFO] Ajánlott oldal keresése a hősnek ({champion_id}), pozíció: {position}...")

        res = await connection.request(
            'get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/{position}/map/11'
        )
        if res.status != 200:
            res = await connection.request(
                'get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/UNSELECTED/map/11'
            )

        recommended_pages = await res.json()
        if not recommended_pages:
            print("[INFO] Auto-Setup: Nem találtam beépített ajánlott oldalt ehhez a hőshöz.")
            return

        first_page = recommended_pages[0]

        if apply_spells:
            spell_ids = first_page.get('summonerSpellIds') or []
            if len(spell_ids) >= 2 and int(spell_ids[0]) != int(spell_ids[1]):
                s1, s2 = order_summoner_spells(spell_ids, FLASH_KEY)
                payload = {'spell1Id': s1, 'spell2Id': s2}
                spell_res = await connection.request(
                    'patch', '/lol-champ-select/v1/session/my-selection', json=payload
                )
                if spell_res.status in (200, 204):
                    print(f"[SUCCESS] Auto-Spells (Flash={FLASH_KEY}): D={payload['spell1Id']}, F={payload['spell2Id']}")
                else:
                    print(f"[ERROR] Auto-Spells sikertelen ({spell_res.status})")
            else:
                print(f"[WARNING] Auto-Spells: Érvénytelen ajánlott spell lista: {spell_ids}")

        if not apply_runes:
            return

        pages_res = await connection.request('get', '/lol-perks/v1/pages')
        pages = await pages_res.json()
        editable_pages = [p for p in pages if p.get('isEditable')]

        if editable_pages:
            await connection.request('delete', f"/lol-perks/v1/pages/{editable_pages[0]['id']}")
        else:
            print("[WARNING] Nincs szerkeszthető rúnaoldalad!")
            return

        raw_perks = first_page.get('perks') or first_page.get('selectedPerkIds') or []
        perks = []
        for p in raw_perks:
            if isinstance(p, dict):
                perk_id = p.get('id') or p.get('perkId') or p.get('perk')
                if perk_id:
                    perks.append(int(perk_id))
            else:
                perks.append(int(p))

        p_style = first_page.get('primaryPerkStyleId') or first_page.get('primaryStyleId') or first_page.get('primaryStyle')
        s_style = first_page.get('secondaryPerkStyleId') or first_page.get('subStyleId') or first_page.get('subStyle')

        if (not p_style or not s_style) and perks:
            keystone_map = {
                8005: 8000, 8008: 8000, 8021: 8000, 8010: 8000,
                8112: 8100, 8124: 8100, 8128: 8100, 9923: 8100,
                8214: 8200, 8229: 8200, 8230: 8200,
                8437: 8400, 8439: 8400, 8465: 8400,
                8351: 8300, 8360: 8300, 8369: 8300,
            }
            if not p_style:
                p_style = keystone_map.get(perks[0], 8000)
            if not s_style and len(perks) > 4:
                p4 = perks[4]
                if p4 == 8299:
                    s_style = 8000
                elif p4 == 8410:
                    s_style = 8300
                elif p4 == 8242:
                    s_style = 8400
                elif str(p4).startswith('80') or str(p4).startswith('91'):
                    s_style = 8000
                elif str(p4).startswith('81') or str(p4).startswith('99'):
                    s_style = 8100
                elif str(p4).startswith('82'):
                    s_style = 8200
                elif str(p4).startswith('83'):
                    s_style = 8300
                elif str(p4).startswith('84'):
                    s_style = 8400
                else:
                    s_style = 8100

        new_page = {
            'name': 'Kraken Auto Rune',
            'primaryStyleId': p_style if p_style else 8000,
            'subStyleId': s_style if s_style else 8100,
            'selectedPerkIds': perks,
            'current': True,
        }

        create_res = await connection.request('post', '/lol-perks/v1/pages', json=new_page)
        if create_res.status in (200, 201):
            print("[SUCCESS] Auto-Rune: Új oldal létrehozva!")

    except Exception as e:
        print(f"[ERROR] Auto-Setup végzetes hiba: {e}")


@connector.ready
async def connect(connection):
    global app_connection, app_loop
    app_connection = connection
    app_loop = asyncio.get_running_loop()
    print("\n[INFO] Successfully connected to League Client!")

    if APPEAR_OFFLINE:
        await connection.request('put', '/lol-chat/v1/me', json={'availability': 'offline'})
    await fetch_lobby_preferences(connection)
    await fetch_gameflow_phase(connection)


@connector.close
async def disconnect(_):
    global app_connection, app_loop
    app_connection = None
    app_loop = None
    set_champ_select_state(False)
    print("[INFO] League Client kapcsolat megszakadt.")


@connector.ws.register('/lol-lobby/v2/lobby', event_types=('CREATE', 'UPDATE'))
async def lobby_changed(connection, event):
    update_preferred_positions(event.data)


@connector.ws.register('/lol-matchmaking/v1/ready-check', event_types=('UPDATE',))
async def ready_check_changed(connection, event):
    if not BOT_RUNNING:
        return
    ready_check_state = event.data
    if ready_check_state and ready_check_state.get('state') == 'InProgress':
        if ready_check_state.get('playerResponse') == 'None':
            print("[MATCH] Meccs találva! Elfogadás...")
            await connection.request('post', '/lol-matchmaking/v1/ready-check/accept')


@connector.ws.register('/lol-gameflow/v1/gameflow-phase', event_types=('CREATE', 'UPDATE'))
async def gameflow_changed(connection, event):
    global EXECUTED_LOCK_ACTIONS, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
    in_cs = event.data == 'ChampSelect'
    set_champ_select_state(in_cs)
    if not in_cs:
        EXECUTED_LOCK_ACTIONS.clear()
        LAST_LOCK_ACTION_ID = None
        LAST_LOCK_POSITION = None
        stop_lock_task(from_gui=False)


@connector.ws.register('/lol-champ-select/v1/session', event_types=('CREATE', 'UPDATE'))
async def champ_select_changed(connection, event):
    global EXECUTED_LOCK_ACTIONS, BOT_RUNNING, LOCK_TASK, LOCK_TARGET_CHAMP, LOCK_INITIAL_CHAMP, LOCK_TARGET_CONFIRMED, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
    set_champ_select_state(True)
    if not BOT_RUNNING:
        return
    session = event.data
    local_cell_id = session.get('localPlayerCellId')
    pos = get_local_position(session, local_cell_id)
    phase = (session.get('timer') or {}).get('phase', '')

    banned = []
    if 'bans' in session:
        banned = session['bans'].get('myTeamBans', []) + session['bans'].get('theirTeamBans', [])

    all_picks = []
    local_pick_action = None
    for action_group in session.get('actions', []):
        for action in action_group:
            if action.get('completed') and action.get('championId', 0) != 0:
                all_picks.append(action['championId'])
            if action.get('actorCellId') == local_cell_id and action.get('type') == 'pick':
                local_pick_action = action

    active_for_intent = get_active_pick_priorities(pos)
    intent_key = f"INTENT_{pos}"
    if (
        phase == 'PLANNING'
        and local_pick_action is not None
        and not local_pick_action.get('completed')
        and active_for_intent
        and intent_key not in EXECUTED_LOCK_ACTIONS
    ):
        intent_target = next(
            (cid for cid in active_for_intent if cid > 0 and cid not in banned and cid not in all_picks),
            None,
        )
        if intent_target is not None:
            if local_pick_action.get('championId') == intent_target:
                EXECUTED_LOCK_ACTIONS.add(intent_key)
            else:
                pick_action_id = local_pick_action['id']
                res = await connection.request(
                    'patch',
                    f'/lol-champ-select/v1/session/actions/{pick_action_id}',
                    json={'championId': intent_target},
                )
                err = '' if res.status in (200, 204) else await res.text()
                print(f"[DEBUG] Pre-ban hover (action={pick_action_id}, champ={intent_target}) -> status={res.status} {err}".rstrip())
                if res.status in (200, 204):
                    EXECUTED_LOCK_ACTIONS.add(intent_key)

    for action_group in session.get('actions', []):
        for action in action_group:
            if action['actorCellId'] == local_cell_id:
                action_id = action['id']

                if action['type'] == 'pick' and action['completed']:
                    prev_target = LOCK_TARGET_CHAMP
                    stop_lock_task(from_gui=False)
                    if prev_target is not None and prev_target != 0 and action.get('championId') != prev_target:
                        BOT_RUNNING = False
                        print("[INFO] Kézi véglegesítés észlelve, bot leállítva.")
                        if app_instance is not None:
                            app_instance.after(0, app_instance.stop_bot)
                        return
                    do_runes = AUTO_RUNES and "RUNES_SET" not in EXECUTED_LOCK_ACTIONS
                    do_spells = AUTO_SPELLS and "SPELLS_SET" not in EXECUTED_LOCK_ACTIONS
                    if (do_runes or do_spells) and action.get('championId', 0) > 0:
                        if do_runes:
                            EXECUTED_LOCK_ACTIONS.add("RUNES_SET")
                        if do_spells:
                            EXECUTED_LOCK_ACTIONS.add("SPELLS_SET")
                        asyncio.create_task(
                            apply_recommended_setup(connection, action['championId'], pos, do_runes, do_spells)
                        )

                elif not action['completed']:
                    if action['type'] == 'ban' and BAN_CHAMPION_ID is not None and action['championId'] != BAN_CHAMPION_ID:
                        await connection.request(
                            'patch',
                            f"/lol-champ-select/v1/session/actions/{action_id}",
                            json={'championId': BAN_CHAMPION_ID},
                        )
                        await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")

                    elif action['type'] == 'pick':
                        active_priorities = get_active_pick_priorities(pos)
                        if not active_priorities:
                            continue
                        if not action.get('isInProgress', False):
                            continue

                        if action_id in EXECUTED_LOCK_ACTIONS:
                            if LAST_LOCK_ACTION_ID == action_id and LAST_LOCK_POSITION != pos:
                                print(f"[INFO] Pozícióváltás ({LAST_LOCK_POSITION} -> {pos}), pick újraszámolása...")
                                EXECUTED_LOCK_ACTIONS.discard(action_id)
                                stop_lock_task(from_gui=False)
                            else:
                                cur_champ = action.get('championId', 0)
                                if LOCK_TARGET_CHAMP is not None:
                                    if LOCK_TARGET_CHAMP == 0:
                                        if not BRAVERY_LOCKING and cur_champ > 0 and cur_champ != LOCK_INITIAL_CHAMP:
                                            BOT_RUNNING = False
                                            stop_lock_task(from_gui=False)
                                            print("[INFO] Kézi hősválasztás észlelve, Bravery lock-in és bot leállítva.")
                                            if app_instance is not None:
                                                app_instance.after(0, app_instance.stop_bot)
                                    else:
                                        if cur_champ == LOCK_TARGET_CHAMP:
                                            LOCK_TARGET_CONFIRMED = True
                                        elif LOCK_TARGET_CONFIRMED and cur_champ != LOCK_TARGET_CHAMP:
                                            BOT_RUNNING = False
                                            stop_lock_task(from_gui=False)
                                            print("[INFO] Kézi hősválasztás észlelve, lock-in és bot leállítva.")
                                            if app_instance is not None:
                                                app_instance.after(0, app_instance.stop_bot)
                                continue

                        target = None
                        for cid in active_priorities:
                            if cid == 0 or (cid not in banned and cid not in all_picks):
                                target = cid
                                break

                        if target is None:
                            return

                        EXECUTED_LOCK_ACTIONS.add(action_id)
                        LAST_LOCK_ACTION_ID = action_id
                        LAST_LOCK_POSITION = pos
                        LOCK_TARGET_CHAMP = target
                        LOCK_INITIAL_CHAMP = action.get('championId', 0)
                        LOCK_TARGET_CONFIRMED = LOCK_INITIAL_CHAMP == target

                        if target > 0 and action['championId'] != target:
                            await connection.request(
                                'patch',
                                f"/lol-champ-select/v1/session/actions/{action_id}",
                                json={'championId': target},
                            )

                        if not BOT_RUNNING:
                            return

                        timer = session.get('timer', {})
                        time_left_ms = timer.get('adjustedTimeLeftInPhase', 0)
                        time_left_sec = time_left_ms / 1000
                        wait_time = max(0, time_left_sec - 10)
                        print(
                            f"[TIMER] pos={pos} | phase={timer.get('phase')} | adj={time_left_ms} ms | total={timer.get('totalTimeInPhase')} ms | wait={wait_time:.2f} s"
                        )

                        async def run_lock(conn, wait_s, tgt, act_id):
                            try:
                                if wait_s > 0:
                                    await asyncio.sleep(wait_s)
                                if not BOT_RUNNING:
                                    return
                                if tgt == 0:
                                    await lock_in_bravery(conn, act_id)
                                else:
                                    await lock_in_champion(conn, act_id, tgt)
                            except asyncio.CancelledError:
                                print("[INFO] Lock-in megszakítva.")
                            except Exception as e:
                                print(f"[ERROR] Lock-in hiba: {e}")

                        LOCK_TASK = asyncio.create_task(run_lock(connection, wait_time, target, action_id))
                        return


class HoldConfirmButton(ctk.CTkCanvas):
    def __init__(
        self,
        master,
        text="Dodge Champ Select",
        confirm_text="You sure?",
        command=None,
        width=260,
        height=32,
        corner_radius=7,
        hold_duration=1.0,
        drain_duration=0.55,
        confirm_timeout=4.0,
        **kwargs,
    ):
        try:
            parent_bg = master._apply_appearance_mode(master.cget("fg_color"))
        except Exception:
            parent_bg = "#242424"

        super().__init__(
            master,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            relief="flat",
            cursor="arrow",
            **kwargs,
        )
        self._parent_bg = parent_bg
        self._text = text
        self._confirm_text = confirm_text
        self._command = command
        self._radius = corner_radius
        self._hold_duration = hold_duration
        self._drain_duration = drain_duration
        self._confirm_timeout = confirm_timeout
        self._font = ctk.CTkFont(size=20, weight="normal")

        self._enabled = False
        self._state = "disabled"
        self._hovered = False
        self._holding = False
        self._progress = 0.0
        self._confirm_remaining = 0.0
        self._ignore_release_after_arm = False
        self._confirm_press_started = False
        self._last_ts = 0.0
        self._tick_id = None

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

        self._draw()

    def _cancel_tick(self):
        if self._tick_id is not None:
            try:
                self.after_cancel(self._tick_id)
            except Exception:
                pass
            self._tick_id = None

    def _ensure_tick(self):
        if self._tick_id is None and self.winfo_exists():
            self._tick_id = self.after(16, self._tick)

    def set_enabled(self, enabled):
        enabled = bool(enabled)
        if self._enabled == enabled and (enabled or self._state == "disabled"):
            return
        self._enabled = enabled
        self._cancel_tick()
        self._holding = False
        self._confirm_press_started = False
        self._ignore_release_after_arm = False
        self._progress = 0.0
        self._confirm_remaining = 0.0
        self._state = "idle" if enabled else "disabled"
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw()

    def reset(self):
        self._cancel_tick()
        self._holding = False
        self._confirm_press_started = False
        self._ignore_release_after_arm = False
        self._progress = 0.0
        self._confirm_remaining = 0.0
        self._state = "idle" if self._enabled else "disabled"
        self._draw()

    def _on_enter(self, _event):
        self._hovered = True
        self._draw()

    def _on_leave(self, _event):
        self._hovered = False
        if self._state == "charging":
            self._holding = False
            self._state = "draining"
            self._last_ts = time.monotonic()
            self._ensure_tick()
        elif self._state == "confirm":
            self._confirm_press_started = False
        self._draw()

    def _on_press(self, _event):
        if not self._enabled or self._state == "disabled":
            return
        if self._state in ("idle", "draining"):
            self._holding = True
            self._state = "charging"
            self._last_ts = time.monotonic()
            self._ensure_tick()
        elif self._state == "confirm":
            self._confirm_press_started = True

    def _on_release(self, event):
        if not self._enabled or self._state == "disabled":
            return
        if self._ignore_release_after_arm:
            self._ignore_release_after_arm = False
            return
        if self._state == "charging":
            self._holding = False
            self._state = "draining"
            self._last_ts = time.monotonic()
            self._ensure_tick()
        elif self._state == "confirm" and self._confirm_press_started:
            self._confirm_press_started = False
            inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
            if inside:
                self.reset()
                if callable(self._command):
                    self._command()

    def _tick(self):
        self._tick_id = None
        if not self.winfo_exists() or not self._enabled:
            return
        now = time.monotonic()
        dt = max(0.0, min(now - self._last_ts, 0.1))
        self._last_ts = now

        if self._state == "charging":
            self._progress = min(1.0, self._progress + dt / self._hold_duration)
            if self._progress >= 1.0:
                self._holding = False
                self._state = "confirm"
                self._ignore_release_after_arm = True
                self._confirm_press_started = False
                self._confirm_remaining = self._confirm_timeout
                self._draw()
                self._ensure_tick()
                return
            self._draw()
            self._ensure_tick()
        elif self._state == "draining":
            self._progress = max(0.0, self._progress - dt / self._drain_duration)
            if self._progress <= 0.0:
                self._state = "idle"
                self._draw()
                return
            self._draw()
            self._ensure_tick()
        elif self._state == "confirm":
            self._confirm_remaining = max(0.0, self._confirm_remaining - dt)
            if self._confirm_remaining <= 0.0:
                self.reset()
                return
            self._draw()
            self._ensure_tick()

    def _draw_rounded_cutouts(self, w, h, r):
        steps = 10
        bg = self._parent_bg

        tl = [(0, 0), (r, 0)]
        tr = [(w, 0), (w - r, 0)]
        bl = [(0, h), (r, h)]
        br = [(w, h), (w - r, h)]

        for i in range(steps + 1):
            t = (math.pi / 2) * (1 - i / steps)
            c = math.cos(t)
            s = math.sin(t)
            tl.append((r - r * c, r - r * s))
            tr.append((w - r + r * c, r - r * s))
            bl.append((r - r * c, h - r + r * s))
            br.append((w - r + r * c, h - r + r * s))

        for pts in (tl, tr, bl, br):
            flat = [coord for pt in pts for coord in pt]
            self.create_polygon(flat, fill=bg, outline="")

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 4 or h < 4:
            return
        r = min(float(self._radius), h / 2.0, w / 2.0)

        if self._state == "disabled":
            base_color = "#4a4a4a"
            text_color = "#9a9a9a"
            label = self._text
        elif self._state == "idle":
            base_color = "#b45309" if self._hovered else "#d97706"
            text_color = "white"
            label = self._text
        elif self._state in ("charging", "draining"):
            base_color = "#b45309"
            text_color = "white"
            label = self._text
        else:
            base_color = "#b91c1c" if self._hovered else "#dc2626"
            text_color = "white"
            label = self._confirm_text

        self.create_rectangle(0, 0, w, h, fill=base_color, outline="")

        if self._state in ("charging", "draining") and self._progress > 0.0:
            self.create_rectangle(0, 0, w * self._progress, h, fill="#dc2626", outline="")
        elif self._state == "confirm" and self._confirm_timeout > 0:
            bar_w = max(0.0, w * (self._confirm_remaining / self._confirm_timeout))
            self.create_rectangle(0, h - 4, bar_w, h, fill="#fca5a5", outline="")

        self._draw_rounded_cutouts(w, h, r)
        self.create_text(w / 2.0, h / 2.0, text=label, fill=text_color, font=self._font)

    def destroy(self):
        self._cancel_tick()
        super().destroy()


class FlashPillSwitch(ctk.CTkCanvas):
    def __init__(self, master, value="D", command=None, width=76, height=28):
        parent_bg = "#1f1f23"
        cur = master
        while cur is not None:
            try:
                fg = cur.cget("fg_color")
                if fg and fg != "transparent":
                    resolved = cur._apply_appearance_mode(fg)
                    if isinstance(resolved, (tuple, list)):
                        resolved = resolved[-1]
                    if isinstance(resolved, str) and resolved.startswith("#"):
                        parent_bg = resolved
                        break
            except Exception:
                pass
            cur = getattr(cur, "master", None)

        scale = 1.0
        try:
            scale = float(ctk.ScalingTracker.get_widget_scaling(master))
        except Exception:
            pass

        w_px = max(56, int(round(width * scale)))
        h_px = max(24, int(round(height * scale)))

        super().__init__(
            master,
            width=w_px,
            height=h_px,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            relief="flat",
            cursor="hand2",
        )
        self._parent_bg = parent_bg
        self._value = value if value in ("D", "F") else "D"
        self._command = command
        self._thumb_pos = 1.0 if self._value == "F" else 0.0
        self._anim_id = None

        font_size = max(2, int(round(5 * scale)))
        self._font = ("Segoe UI", font_size, "bold")

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Button-1>", self._on_click)
        self._draw()

    def set(self, value):
        if value not in ("D", "F"):
            return
        self._value = value
        self._start_anim()

    def get(self):
        return self._value

    def _on_click(self, event):
        w = self.winfo_width() or 78
        if event.x < w * 0.45:
            next_val = "D"
        elif event.x > w * 0.55:
            next_val = "F"
        else:
            next_val = "F" if self._value == "D" else "D"

        if next_val != self._value:
            self._value = next_val
            self._start_anim()
            if callable(self._command):
                self._command(self._value)

    def _start_anim(self):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except Exception:
                pass
            self._anim_id = None
        self._step_anim()

    def _step_anim(self):
        self._anim_id = None
        target = 1.0 if self._value == "F" else 0.0
        diff = target - self._thumb_pos
        if abs(diff) < 0.04:
            self._thumb_pos = target
            self._draw()
            return
        self._thumb_pos += diff * 0.35
        self._draw()
        if self.winfo_exists():
            self._anim_id = self.after(14, self._step_anim)

    def _round_rect(self, x1, y1, x2, y2, r, **kwargs):
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(pts, smooth=True, **kwargs)

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or 78
        h = self.winfo_height() or 28
        pad = 2

        self._round_rect(0, 0, w, h, h / 2, fill="#121216", outline="#3f3f46", width=1)

        half = (w - pad * 2) / 2
        tx1 = pad + self._thumb_pos * half
        tx2 = tx1 + half
        thumb_color = "#1f6aa5" if self._thumb_pos < 0.5 else "#b45309"
        self._round_rect(tx1, pad, tx2, h - pad, (h - pad * 2) / 2, fill=thumb_color, outline="")

        d_color = "#ffffff" if self._value == "D" else "#9ca3af"
        f_color = "#ffffff" if self._value == "F" else "#9ca3af"
        self.create_text(w * 0.25, h / 2, text="D", fill=d_color, font=self._font)
        self.create_text(w * 0.75, h / 2, text="F", fill=f_color, font=self._font)

    def destroy(self):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except Exception:
                pass
            self._anim_id = None
        super().destroy()


class AutoQueueApp(ctk.CTk):
    def __init__(self):
        global app_instance, FLASH_KEY, STOP_ANNOY
        super().__init__()
        app_instance = self
        self.title("Kraken")
        self.geometry("420x575")
        self.minsize(420, 575)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        ctk.set_appearance_mode("dark")

        saved_autofill, saved_flash_key, saved_stop_annoy = load_config()
        FLASH_KEY = saved_flash_key
        STOP_ANNOY = saved_stop_annoy
        self._spells_popover_open = False
        self._status_clear_id = None

        icon_path = resource_path("ikon_white.ico")
        if os.path.exists(icon_path):
            self._apply_window_icon(icon_path)
            self.after(250, lambda p=icon_path: self._apply_window_icon(p))
        else:
            print(f"[INFO] Nem található ikonfájl: {icon_path}")

        ctk.CTkLabel(
            self,
            text="Kraken LoL AutoQueue Client",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(side="top", pady=(16, 8))

        ctk.CTkLabel(
            self,
            text="Made by Danka Ábel\nBubekotty#EUNE",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(side="bottom", pady=(0, 8))

        self.dodge_status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#f87171",
            height=32,
        )
        self.dodge_status_label.pack(side="bottom", pady=(0, 2))

        self.dodge_btn = HoldConfirmButton(
            self,
            text="Dodge Champ Select",
            confirm_text="Are you sure?",
            command=self.execute_dodge,
            width=460,
            height=64,
            corner_radius=7,
            hold_duration=1.0,
            drain_duration=0.55,
            confirm_timeout=4.0,
        )
        self.dodge_btn.pack(side="bottom", pady=(2, 2))

        btn_f = ctk.CTkFrame(self, fg_color="transparent")
        btn_f.pack(side="bottom", pady=(10, 6))
        self.start_btn = ctk.CTkButton(btn_f, text="Start", command=self.start_bot, fg_color="#1d8f3e", width=120)
        self.start_btn.pack(side="left", padx=10)
        self.cancel_btn = ctk.CTkButton(
            btn_f, text="Cancel", command=self.stop_bot, fg_color="#c42b2b", state="disabled", width=120
        )
        self.cancel_btn.pack(side="right", padx=10)

        self.tabs = ctk.CTkTabview(self, width=380, height=345, command=self._close_spells_popover)
        self.tabs.pack(side="top", padx=16, pady=(2, 4), fill="both", expand=True)
        self.main_tab = self.tabs.add("Main")
        autofill_tab = self.tabs.add("Autofill")

        self.pick_entries = []
        for i in range(4):
            e = ctk.CTkEntry(self.main_tab, placeholder_text=f"Pick Option {i + 1}", width=250)
            e.pack(pady=4)
            e.bind('<KeyRelease>', lambda ev, e=e: self.autocomplete(ev, e))
            self.pick_entries.append(e)

        self.ban_entry = ctk.CTkEntry(
            self.main_tab, placeholder_text="Ban Champion", width=250, border_color="#c42b2b"
        )
        self.ban_entry.pack(pady=(14, 8))
        self.ban_entry.bind('<KeyRelease>', lambda ev, e=self.ban_entry: self.autocomplete(ev, e))

        self.misc_f = ctk.CTkFrame(self.main_tab, fg_color="transparent")
        self.misc_f.pack(pady=4)
        self.offline_checkbox = ctk.CTkCheckBox(
            self.misc_f, text="Appear Offline", command=self.toggle_offline
        )
        self.offline_checkbox.pack(side="left", padx=10)
        self.stop_annoy_checkbox = ctk.CTkCheckBox(
            self.misc_f, text="Stop Annoy", command=self.toggle_stop_annoy
        )
        self.stop_annoy_checkbox.pack(side="left", padx=10)
        if STOP_ANNOY:
            self.stop_annoy_checkbox.select()

        self.auto_f = ctk.CTkFrame(self.main_tab, fg_color="transparent")
        self.auto_f.pack(pady=4)
        self.autorune_checkbox = ctk.CTkCheckBox(self.auto_f, text="Auto Runes", command=self.toggle_autorunes)
        self.autorune_checkbox.pack(side="left", padx=10)
        self.autospells_checkbox = ctk.CTkCheckBox(self.auto_f, text="Auto Spells", command=self.toggle_autospells)
        self.autospells_checkbox.pack(side="left", padx=(6, 0))
        self.spells_settings_btn = ctk.CTkButton(
            self.auto_f,
            text="\u2699",
            width=26,
            height=24,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#3f3f46",
            text_color="#a1a1aa",
            font=ctk.CTkFont(size=15),
            command=self.toggle_spells_popover,
        )
        self.spells_settings_btn.pack(side="left", padx=(0, 2))

        self.spells_popover = ctk.CTkFrame(
            self.main_tab,
            fg_color="#1f1f23",
            border_color="#3f3f46",
            border_width=1,
            corner_radius=12,
        )
        pop_inner = ctk.CTkFrame(self.spells_popover, fg_color="transparent")
        pop_inner.pack(padx=12, pady=8)

        ctk.CTkLabel(
            pop_inner,
            text="Flash",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#e4e4e7",
        ).pack(side="left", padx=(0, 10))

        self.flash_pill = FlashPillSwitch(
            pop_inner,
            value=FLASH_KEY,
            command=self.on_flash_key_change,
            width=76,
            height=28,
        )
        self.flash_pill.pack(side="left")

        ctk.CTkLabel(
            autofill_tab,
            text="Ignored if assigned role matches lobby choice",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(pady=(4, 10))
        self.role_entries = {}
        role_labels = {
            "TOP": "Top",
            "JUNGLE": "Jungle",
            "MIDDLE": "Mid",
            "BOTTOM": "ADC",
            "UTILITY": "Support",
        }
        for role in ROLES:
            row = ctk.CTkFrame(autofill_tab, fg_color="transparent")
            row.pack(pady=6, fill="x", padx=10)
            ctk.CTkLabel(row, text=role_labels[role], width=75, anchor="w").pack(side="left")
            e = ctk.CTkEntry(row, placeholder_text=f"{role_labels[role]} fallback", width=240)
            e.pack(side="left", padx=(6, 0), fill="x", expand=True)
            e.bind('<KeyRelease>', lambda ev, e=e: self.autocomplete(ev, e))
            self.role_entries[role] = e
        for role, value in saved_autofill.items():
            if value:
                self.role_entries[role].insert(0, value)

        self.bind("<Button-1>", self._on_global_click, add="+")

        _reset_annoy_state()
        _annoy_thread_stop.clear()
        if _user32 is not None:
            threading.Thread(target=_stop_annoy_loop, daemon=True).start()
        threading.Thread(target=connector.start, daemon=True).start()

    def _apply_window_icon(self, icon_path):
        if not self.winfo_exists():
            return
        try:
            self.iconbitmap(icon_path)
        except Exception as e:
            print(f"[WARNING] Ikon beállítása sikertelen: {e}")

    def toggle_spells_popover(self):
        if self._spells_popover_open:
            self._close_spells_popover()
        else:
            self._spells_popover_open = True
            self.spells_settings_btn.configure(fg_color="#3f3f46", text_color="#ffffff")
            self.spells_popover.pack(after=self.auto_f, pady=(4, 0))

    def _close_spells_popover(self):
        if not self._spells_popover_open:
            return
        self._spells_popover_open = False
        self.spells_popover.pack_forget()
        if self.winfo_exists():
            self.spells_settings_btn.configure(fg_color="transparent", text_color="#a1a1aa")

    def _on_global_click(self, event):
        if not self._spells_popover_open:
            return
        widget = event.widget
        if isinstance(widget, str):
            return
        cur = widget
        while cur is not None:
            if cur is self.spells_popover or cur is self.spells_settings_btn:
                return
            cur = getattr(cur, "master", None)
        self._close_spells_popover()

    def autocomplete(self, event, entry):
        if event.keysym in ('BackSpace', 'Delete', 'Tab'):
            return
        typed = entry.get()
        if len(typed) < 2:
            return
        match = next((n for n in CHAMP_NAMES_DISPLAY if n.lower().startswith(typed.lower())), None)
        if match and match.lower() != typed.lower():
            entry.delete(0, 'end')
            entry.insert(0, match)
            entry.select_range(len(typed), 'end')

    def toggle_offline(self):
        global APPEAR_OFFLINE
        APPEAR_OFFLINE = self.offline_checkbox.get()
        if app_connection and app_loop:
            status = 'offline' if APPEAR_OFFLINE else 'chat'
            asyncio.run_coroutine_threadsafe(
                app_connection.request('put', '/lol-chat/v1/me', json={'availability': status}),
                app_loop,
            )

    def toggle_stop_annoy(self):
        global STOP_ANNOY
        STOP_ANNOY = bool(self.stop_annoy_checkbox.get())
        _reset_annoy_state()
        save_config(self.role_entries, FLASH_KEY, STOP_ANNOY)
        if STOP_ANNOY:
            print("[INFO] Stop Annoy bekapcsolva.")
        else:
            print("[INFO] Stop Annoy kikapcsolva.")

    def toggle_autorunes(self):
        global AUTO_RUNES
        AUTO_RUNES = self.autorune_checkbox.get()

    def toggle_autospells(self):
        global AUTO_SPELLS
        AUTO_SPELLS = self.autospells_checkbox.get()

    def on_flash_key_change(self, choice):
        global FLASH_KEY
        FLASH_KEY = choice if choice in ("D", "F") else "D"
        save_config(self.role_entries, FLASH_KEY, STOP_ANNOY)

    def _set_entries_state(self, state):
        for entry in self.pick_entries:
            entry.configure(state=state)
        for entry in self.role_entries.values():
            entry.configure(state=state)
        self.ban_entry.configure(state=state)

    def set_dodge_enabled(self, enabled):
        if not self.winfo_exists():
            return
        self.dodge_btn.set_enabled(enabled)

    def _clear_dodge_status(self):
        self._status_clear_id = None
        if self.winfo_exists():
            self.dodge_status_label.configure(text="")

    def show_dodge_error(self, msg):
        if not self.winfo_exists():
            return
        if self._status_clear_id is not None:
            try:
                self.after_cancel(self._status_clear_id)
            except Exception:
                pass
        self.dodge_status_label.configure(text=msg)
        self._status_clear_id = self.after(6000, self._clear_dodge_status)

    def execute_dodge(self):
        if not IN_CHAMP_SELECT:
            print("[INFO] Már nem vagy hősválasztásban, dodge megszakítva.")
            self.set_dodge_enabled(False)
            return
        if app_connection and app_loop and app_loop.is_running():
            self.stop_bot()
            asyncio.run_coroutine_threadsafe(dodge_champ_select(app_connection), app_loop)
        else:
            print("[ERROR] Nincs aktív kapcsolat a League Clienttel!")
            self.show_dodge_error("Nincs aktív kapcsolat a League Clienttel!")

    def start_bot(self):
        global PICK_PRIORITIES, ROLE_PICK_PRIORITIES, BAN_CHAMPION_ID, APPEAR_OFFLINE, AUTO_RUNES, AUTO_SPELLS, STOP_ANNOY, FLASH_KEY, BOT_RUNNING, EXECUTED_LOCK_ACTIONS, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
        stop_lock_task(from_gui=True)
        EXECUTED_LOCK_ACTIONS.clear()
        LAST_LOCK_ACTION_ID = None
        LAST_LOCK_POSITION = None
        PICK_PRIORITIES = [
            cid for e in self.pick_entries
            if (cid := parse_champ_id(e.get())) is not None
        ]
        ROLE_PICK_PRIORITIES = {
            role: ([cid] if (cid := parse_champ_id(entry.get())) is not None else [])
            for role, entry in self.role_entries.items()
        }
        ban_cid = parse_champ_id(self.ban_entry.get())
        BAN_CHAMPION_ID = ban_cid if (ban_cid is not None and ban_cid > 0) else None
        APPEAR_OFFLINE = self.offline_checkbox.get()
        AUTO_RUNES = self.autorune_checkbox.get()
        AUTO_SPELLS = self.autospells_checkbox.get()
        STOP_ANNOY = bool(self.stop_annoy_checkbox.get())
        selected_flash = self.flash_pill.get()
        FLASH_KEY = selected_flash if selected_flash in ("D", "F") else "D"
        BOT_RUNNING = True
        if app_connection and app_loop:
            asyncio.run_coroutine_threadsafe(fetch_lobby_preferences(app_connection), app_loop)
            asyncio.run_coroutine_threadsafe(fetch_gameflow_phase(app_connection), app_loop)

        save_config(self.role_entries, FLASH_KEY, STOP_ANNOY)
        self._set_entries_state("disabled")
        self.start_btn.configure(state="disabled", text="Running...")
        self.cancel_btn.configure(state="normal")

    def stop_bot(self):
        global BOT_RUNNING
        BOT_RUNNING = False
        stop_lock_task(from_gui=True)
        if not self.winfo_exists():
            return

        self._set_entries_state("normal")
        self.start_btn.configure(state="normal", text="Start")
        self.cancel_btn.configure(state="disabled")

    def on_closing(self):
        global app_instance
        _annoy_thread_stop.set()
        if self._status_clear_id is not None:
            try:
                self.after_cancel(self._status_clear_id)
            except Exception:
                pass
            self._status_clear_id = None
        self.stop_bot()
        save_config(self.role_entries, FLASH_KEY, STOP_ANNOY)
        app_instance = None
        self.destroy()


if __name__ == "__main__":
    AutoQueueApp().mainloop()
