"""Measure the real Start-menu launch route (wscript app.vbs) on a private desktop.

Never displayed: no SwitchDesktop, keyboard, clipboard or user-window access. Each
variant is an isolated copy of an app tree (own port, own Edge profile, own data), so
two trees (e.g. git HEAD before a change and the working tree after) can be measured
alternately under the same machine load.

Three states are timed, from just before wscript starts until:
  window   a visible 'minimal-editor' Edge app window exists (restored, for `open`)
  ready    the server has served the page's first document request (`cold`, `warm`)
  exit     the wscript launcher exits (the Start menu action has finished)
  cold  = no server, no window      warm = server running, no window
  open  = window open but minimized (the launcher must restore it)

usage: python tests/launch_bench.py --rounds 5 before=<repo-root> after=<repo-root>
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
import uuid
import gui_desktop as gui

ROOT = gui.ROOT
get_text = gui.get_text
FILES = ("scripts/app.vbs", "scripts/browser-app.vbs", "scripts/launch-editor.ps1", "scripts/focus-editor.ps1",
         "scripts/bootstrap.mjs", "scripts/server.mjs", "scripts/memo-store.mjs",
         "scripts/upgrade-server.ps1", "prototypes/web/editor.html", "assets/minimal-editor.svg",
         "build/launcher.exe")
OPTIONAL = ("build/launcher.exe", "scripts/browser-app.vbs")
LOG_HOOK = ("const url=new URL(req.url,`http://127.0.0.1:${port}`);",
            "const url=new URL(req.url,`http://127.0.0.1:${port}`);"
            "fs.appendFileSync(path.join(root,'.work/hits.txt'),Date.now()+' '+req.method+' '+url.pathname+'\\n');")
CONSOLE_CLASSES = ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "PseudoConsoleWindow")


def snapshot():
    found = []

    @gui.CALLBACK
    def visit(hwnd, _):
        cls, title = C.create_unicode_buffer(256), C.create_unicode_buffer(512)
        gui.get_class(hwnd, cls, len(cls))
        get_text(hwnd, title, len(title))
        found.append((hwnd, cls.value, title.value, bool(gui.visible(hwnd)), bool(gui.iconic(hwnd))))
        return True

    gui.enum_windows(visit, 0)
    return found


def editor_window():
    for hwnd, cls, title, visible, iconic in snapshot():
        if cls == "Chrome_WidgetWin_1" and visible and title.removesuffix(" - Microsoft Edge") == "minimal-editor":
            return hwnd, iconic
    return None


class App:
    def __init__(self, label, source, folder, port):
        self.label, self.port = label, port
        self.root = folder / label
        for relative in FILES:
            if not (source / relative).is_file():
                # Optional: the launcher is not built everywhere; browser-app.vbs exists only before this change.
                assert relative in OPTIONAL, f"{source} lacks {relative}"
                continue
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / relative, target)
        server = self.root / "scripts/server.mjs"
        text = server.read_text(encoding="utf-8")
        assert LOG_HOOK[0] in text, "server.mjs changed; update LOG_HOOK"
        server.write_text(text.replace(*LOG_HOOK), encoding="utf-8")
        (self.root / ".work").mkdir()
        (self.root / "data").mkdir()
        (self.root / "data/web.txt").write_text("isolated bench draft", encoding="utf-8")
        (self.root / ".work/server.json").write_text(json.dumps({"port": port, "token": "bench-" + label}), encoding="utf-8")
        self.profile = self.root / ".work/edge-profile"
        self.states = ("cold", "open", "warm")
        if label.startswith("floor"):
            # Reference: wscript -> node bootstrap.mjs only (no window detection, so no `open`).
            vbs = ['Set shell = CreateObject("WScript.Shell")',
                   'Set files = CreateObject("Scripting.FileSystemObject")',
                   'repo = files.GetParentFolderName(files.GetParentFolderName(WScript.ScriptFullName))',
                   'WScript.Quit shell.Run("node.exe """ & repo & "\\scripts\\bootstrap.mjs""", 0, True)']
            (self.root / "scripts/app.vbs").write_text("\r\n".join(vbs) + "\r\n", encoding="ascii")
            self.states = ("cold", "warm")
        self.exe = (self.root / "build/launcher.exe").is_file()

    def health_pid(self):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1) as response:
                return json.load(response)["pid"]
        except OSError:
            return None

    def close_window(self):
        found = editor_window()
        if found:
            gui.post_message(found[0], 0x0010, 0, 0)
        until = time.monotonic() + 20
        while time.monotonic() < until:
            if not editor_window() and gui.edge_process_count(self.profile) == 0:
                return
            time.sleep(0.25)
        raise AssertionError(f"{self.label}: Edge did not exit")

    def stop_server(self):
        pid = self.health_pid()
        if pid:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            until = time.monotonic() + 10
            while time.monotonic() < until and self.health_pid():
                time.sleep(0.1)
            assert not self.health_pid(), f"{self.label}: server did not stop"

    def prepare(self, state):
        if state == "cold":
            self.close_window()
            self.stop_server()
        elif state == "warm":
            self.close_window()
            assert self.health_pid(), "warm needs a running server"
        elif state == "open":
            found = editor_window()
            assert found, "open needs a window from the previous trial"
            time.sleep(1.0)
            gui.show_window(found[0], 6)
            gui.eventually(lambda: gui.iconic(found[0]), "could not minimize")

    def trial(self, state):
        self.prepare(state)
        hits = self.root / ".work/hits.txt"
        hits.write_text("", encoding="utf-8")
        before = editor_window()
        epoch, start = time.time(), time.perf_counter()
        process = subprocess.Popen(["wscript.exe", str(self.root / "scripts/app.vbs")],
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        record, console = {}, 0
        while time.perf_counter() - start < 25:
            now = time.perf_counter() - start
            if "exit" not in record and process.poll() is not None:
                record["exit"], record["rc"] = now, process.returncode
            windows = snapshot()
            console += any(cls in CONSOLE_CLASSES and visible for _, cls, _, visible, _ in windows)
            if "window" not in record:
                for hwnd, cls, title, visible, iconic in windows:
                    if cls == "Chrome_WidgetWin_1" and visible and title.removesuffix(" - Microsoft Edge") == "minimal-editor":
                        if state != "open" or (before and hwnd == before[0] and not iconic):
                            record["window"] = now
            if state != "open" and "ready" not in record:
                for line in hits.read_text(encoding="utf-8").splitlines():
                    stamp, method, path = line.split(" ", 2)
                    if method == "GET" and (path.startswith("/api/memos/") or path == "/api/document"):
                        record["ready"] = int(stamp) / 1000 - epoch
                        break
            if "exit" in record and "window" in record and (state == "open" or "ready" in record):
                break
            time.sleep(0.003)
        record["console_samples"] = console
        for key in ("window", "exit") + (() if state == "open" else ("ready",)):
            assert key in record, f"{self.label} {state}: no {key}: {record}"
        assert record["rc"] == 0, record
        # A second window would show up here; there must be exactly one editor window.
        time.sleep(0.5)
        assert sum(1 for _, cls, title, vis, _ in snapshot()
                   if cls == "Chrome_WidgetWin_1" and vis and title.removesuffix(" - Microsoft Edge") == "minimal-editor") == 1
        return {key: round(value * 1000) if isinstance(value, float) else value for key, value in record.items()}

    def shutdown(self):
        found = editor_window()
        if found:
            gui.post_message(found[0], 0x0010, 0, 0)
        self.stop_server()


def child(folder, expected_desktop, variants, rounds):
    name = C.create_unicode_buffer(256)
    gui.checked(gui.get_object_info(gui.get_thread_desktop(gui.get_thread_id()), 2, name, C.sizeof(name), C.byref(W.DWORD())))
    assert name.value == expected_desktop, "Refusing GUI test outside owned desktop"
    apps = [App(label, Path(source), folder, 43131 + index) for index, (label, source) in enumerate(variants)]
    samples = {app.label: {state: [] for state in app.states} for app in apps}
    try:
        # One throw-away launch per tree warms the OS file cache and profile first.
        for app in apps:
            app.trial("cold")
            app.shutdown()
            app.close_window()
        for round_number in range(rounds):
            for app in (apps if round_number % 2 == 0 else apps[::-1]):
                for state in app.states:
                    samples[app.label][state].append(app.trial(state))
        summary = {}
        for label, states in samples.items():
            summary[label] = {}
            for state, trials in states.items():
                summary[label][state] = {key: {"median": round(statistics.median(t[key] for t in trials)),
                                               "min": min(t[key] for t in trials), "max": max(t[key] for t in trials),
                                               "all": [t[key] for t in trials]}
                                         for key in ("window", "ready", "exit") if key in trials[0]}
                summary[label][state]["console_samples"] = sum(t["console_samples"] for t in trials)
        return {"passed": True, "rounds": rounds, "exe": {app.label: app.exe for app in apps}, "summary": summary}
    finally:
        for app in apps:
            try:
                app.shutdown()
            except BaseException:
                traceback.print_exc()


def parent(variants, rounds):
    (ROOT / ".work").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="launch-bench-", dir=ROOT / ".work"))
    name = "MinimalEditorBench_" + uuid.uuid4().hex
    desktop = job = None
    pi = gui.ProcessInfo()
    assigned = False
    try:
        desktop = gui.checked(gui.create_desktop(name, None, None, 0, 0x00BF, None))
        job = gui.checked(gui.create_job(None, None))
        limits = gui.ExtendedLimits()
        limits.basic.flags = 0x2000
        gui.checked(gui.set_job(job, 9, C.byref(limits), C.sizeof(limits)))
        si = gui.StartupInfo()
        si.cb, si.desktop = C.sizeof(si), name
        argv = [sys.executable, str(Path(__file__).resolve()), "--child", str(folder), name, str(rounds)]
        argv += [f"{label}={source}" for label, source in variants]
        command = C.create_unicode_buffer(subprocess.list2cmdline(argv))
        gui.checked(gui.create_process(sys.executable, command, None, None, False, 0x08000004, None, str(ROOT),
                                       C.byref(si), C.byref(pi)))
        gui.checked(gui.assign_job(job, pi.process))
        assigned = True
        if gui.resume(pi.thread) == 0xFFFFFFFF:
            raise C.WinError(C.get_last_error())
        assert gui.wait(pi.process, 40 * 60 * 1000) == 0, "bench timed out"
        report = folder / "result.json"
        result = json.loads(report.read_text(encoding="utf-8"))
        assert result.get("passed"), result
        for label, states in result["summary"].items():
            for state, keys in states.items():
                cells = [f"{key} median {value['median']} ms {value['all']}" for key, value in keys.items() if isinstance(value, dict)]
                print(f"{label:8} {state:5} " + " | ".join(cells) + f" | console flashes sampled: {keys['console_samples']}")
        print("report:", report)
    finally:
        if pi.process and not assigned:
            gui.terminate(pi.process, 1)
        if job:
            gui.close(job)
        if pi.process:
            gui.wait(pi.process, 5000)
            gui.close(pi.process)
        if pi.thread:
            gui.close(pi.thread)
        if desktop:
            gui.checked(gui.close_desktop(desktop))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        folder = Path(sys.argv[2])
        parsed = [tuple(item.split("=", 1)) for item in sys.argv[5:]]
        try:
            outcome = child(folder, sys.argv[3], parsed, int(sys.argv[4]))
        except BaseException:
            outcome = {"passed": False, "error": traceback.format_exc()}
        (folder / "result.json").write_text(json.dumps(outcome, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(0 if outcome["passed"] else 1)
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--rounds", type=int, default=5)
    arguments.add_argument("variants", nargs="+", help="label=repo-root")
    options = arguments.parse_args()
    parent([tuple(item.split("=", 1)) for item in options.variants], options.rounds)
