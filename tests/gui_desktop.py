"""Win32 helpers shared by the hidden-desktop tests (edge_desktop.py, launch_bench.py, private_desktop.py).

Window enumeration and geometry, private-desktop and kill-on-close job creation, and a polling helper.
No SwitchDesktop, keyboard, clipboard, or user-window operations are used here.
"""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
K = C.WinDLL("kernel32", use_last_error=True)
U = C.WinDLL("user32", use_last_error=True)


class StartupInfo(C.Structure):
    _fields_ = [("cb", W.DWORD), ("reserved", W.LPWSTR),
                ("desktop", W.LPWSTR), ("title", W.LPWSTR),
                ("x", W.DWORD), ("y", W.DWORD), ("width", W.DWORD),
                ("height", W.DWORD), ("chars_x", W.DWORD),
                ("chars_y", W.DWORD), ("fill", W.DWORD),
                ("flags", W.DWORD), ("show", W.WORD),
                ("reserved_size", W.WORD), ("reserved_data", C.c_void_p),
                ("stdin", W.HANDLE), ("stdout", W.HANDLE), ("stderr", W.HANDLE)]


class ProcessInfo(C.Structure):
    _fields_ = [("process", W.HANDLE), ("thread", W.HANDLE),
                ("pid", W.DWORD), ("tid", W.DWORD)]


class BasicLimits(C.Structure):
    _fields_ = [("process_time", C.c_int64), ("job_time", C.c_int64),
                ("flags", W.DWORD), ("min_working", C.c_size_t),
                ("max_working", C.c_size_t), ("active_processes", W.DWORD),
                ("affinity", C.c_size_t), ("priority", W.DWORD),
                ("scheduling", W.DWORD)]


class ExtendedLimits(C.Structure):
    _fields_ = [("basic", BasicLimits), ("io", C.c_uint64 * 6),
                ("process_memory", C.c_size_t), ("job_memory", C.c_size_t),
                ("peak_process_memory", C.c_size_t), ("peak_job_memory", C.c_size_t)]


CALLBACK = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)


class MonitorInfo(C.Structure):
    _fields_ = [("size", W.DWORD), ("monitor", W.RECT), ("work", W.RECT), ("flags", W.DWORD)]


def bind(dll, name, result, args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, args
    return fn


create_desktop = bind(U, "CreateDesktopW", W.HANDLE,
                      [W.LPCWSTR, C.c_void_p, C.c_void_p, W.DWORD, W.DWORD, C.c_void_p])
close_desktop = bind(U, "CloseDesktop", W.BOOL, [W.HANDLE])
get_thread_desktop = bind(U, "GetThreadDesktop", W.HANDLE, [W.DWORD])
get_thread_id = bind(K, "GetCurrentThreadId", W.DWORD, [])
get_object_info = bind(U, "GetUserObjectInformationW", W.BOOL,
                       [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)])
enum_windows = bind(U, "EnumWindows", W.BOOL, [CALLBACK, W.LPARAM])
get_class = bind(U, "GetClassNameW", C.c_int, [W.HWND, W.LPWSTR, C.c_int])
get_pid = bind(U, "GetWindowThreadProcessId", W.DWORD, [W.HWND, C.POINTER(W.DWORD)])
visible = bind(U, "IsWindowVisible", W.BOOL, [W.HWND])
iconic = bind(U, "IsIconic", W.BOOL, [W.HWND])
show_window = bind(U, "ShowWindow", W.BOOL, [W.HWND, C.c_int])
get_window_rect = bind(U, "GetWindowRect", W.BOOL, [W.HWND, C.POINTER(W.RECT)])
get_window_long = bind(U, "GetWindowLongW", C.c_long, [W.HWND, C.c_int])
monitor_from_window = bind(U, "MonitorFromWindow", W.HANDLE, [W.HWND, W.DWORD])
get_monitor_info = bind(U, "GetMonitorInfoW", W.BOOL, [W.HANDLE, C.POINTER(MonitorInfo)])
post_message = bind(U, "PostMessageW", W.BOOL, [W.HWND, W.UINT, W.WPARAM, W.LPARAM])
create_job = bind(K, "CreateJobObjectW", W.HANDLE, [C.c_void_p, W.LPCWSTR])
set_job = bind(K, "SetInformationJobObject", W.BOOL,
               [W.HANDLE, C.c_int, C.c_void_p, W.DWORD])
assign_job = bind(K, "AssignProcessToJobObject", W.BOOL, [W.HANDLE, W.HANDLE])
create_process = bind(K, "CreateProcessW", W.BOOL,
                      [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL,
                       W.DWORD, C.c_void_p, W.LPCWSTR, C.POINTER(StartupInfo),
                       C.POINTER(ProcessInfo)])
resume = bind(K, "ResumeThread", W.DWORD, [W.HANDLE])
wait = bind(K, "WaitForSingleObject", W.DWORD, [W.HANDLE, W.DWORD])
get_exit = bind(K, "GetExitCodeProcess", W.BOOL, [W.HANDLE, C.POINTER(W.DWORD)])
terminate = bind(K, "TerminateProcess", W.BOOL, [W.HANDLE, W.UINT])
close = bind(K, "CloseHandle", W.BOOL, [W.HANDLE])


def checked(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


def windows():
    found = []

    @CALLBACK
    def visit(hwnd, _):
        name = C.create_unicode_buffer(256)
        get_class(hwnd, name, len(name))
        pid = W.DWORD()
        get_pid(hwnd, C.byref(pid))
        found.append({"hwnd": hwnd, "pid": pid.value, "class": name.value,
                      "visible": bool(visible(hwnd)), "minimized": bool(iconic(hwnd))})
        return True

    C.set_last_error(0)
    if not enum_windows(visit, 0) and C.get_last_error():
        raise C.WinError(C.get_last_error())
    return found


get_text = bind(U, "GetWindowTextW", C.c_int, [W.HWND, W.LPWSTR, C.c_int])


def edge_editor_windows():
    """Visible Edge app windows titled minimal-editor on this desktop: [(hwnd, minimized)]."""
    found = []

    @CALLBACK
    def visit(hwnd, _):
        name = C.create_unicode_buffer(256)
        get_class(hwnd, name, len(name))
        if name.value == "Chrome_WidgetWin_1" and visible(hwnd):
            title = C.create_unicode_buffer(512)
            get_text(hwnd, title, len(title))
            if title.value.removesuffix(" - Microsoft Edge") == "minimal-editor":
                found.append((hwnd, bool(iconic(hwnd))))
        return True

    enum_windows(visit, 0)
    return found


def window_geometry(hwnd):
    """(window rect, monitor rect, has title bar) of a window, for fullscreen() and for failure messages."""
    rect = W.RECT()
    checked(get_window_rect(hwnd, C.byref(rect)))
    info = MonitorInfo()
    info.size = C.sizeof(info)
    checked(get_monitor_info(monitor_from_window(hwnd, 2), C.byref(info)))  # MONITOR_DEFAULTTONEAREST
    box = lambda r: (r.left, r.top, r.right, r.bottom)
    return box(rect), box(info.monitor), bool(get_window_long(hwnd, -16) & 0x00C00000)  # GWL_STYLE, WS_CAPTION


def fullscreen(hwnd):
    """True when the window has no title bar and covers its whole monitor, taskbar included.
    Edge's fullscreen window is 1px short at the bottom (3072x1727 on a 3072x1728 monitor), hence the 2px slack."""
    window, monitor, captioned = window_geometry(hwnd)
    covers = (window[0] <= monitor[0] + 2 and window[1] <= monitor[1] + 2
              and window[2] >= monitor[2] - 2 and window[3] >= monitor[3] - 2)
    return covers and not captioned


def console_windows_visible():
    """True while any visible console window exists (a launcher flashing a console)."""
    return any(w["visible"] and w["class"] in ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "PseudoConsoleWindow")
               for w in windows())


def edge_process_count(profile):
    """Edge processes started with this user-data-dir (a closed window leaves Edge exiting for a moment)."""
    script = ("@(Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object "
              f"{{ $_.CommandLine -like '*{profile}*' }}).Count")
    out = subprocess.run(["pwsh.exe", "-NoProfile", "-Command", script], capture_output=True, text=True,
                         creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).stdout.strip()
    return int(out or 0)


def eventually(predicate, message, seconds=8, detail=None):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        result = predicate()
        if result:
            return result
        time.sleep(0.04)
    raise AssertionError(message + ": " + repr(detail() if detail else windows()))
