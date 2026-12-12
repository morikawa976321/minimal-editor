"""Test the real Windows app launcher on a private desktop, never displayed.

Only isolated copies of the app and their dedicated profiles are opened. The parent
owns a kill-on-close job containing every descendant. No SwitchDesktop exists.
Two routes are covered: the PowerShell route (no build/launcher.exe, as after a clone)
and the build/launcher.exe route that scripts/app.vbs prefers (build it first with
scripts/build-launcher.ps1).
"""
import ctypes as C
from ctypes import wintypes as W
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import uuid
import urllib.request
import gui_desktop as gui

ROOT = gui.ROOT
ROUTE_FILES = ("scripts/app.vbs", "scripts/server.mjs", "scripts/memo-store.mjs", "prototypes/web/editor.html")
POWERSHELL_FILES = ("scripts/launch-editor.ps1", "scripts/focus-editor.ps1", "scripts/bootstrap.mjs",
                    "scripts/upgrade-server.ps1")
# A running server of an older protocol, as left behind by a previous version.
OLD_SERVER = (
    "import http from 'node:http';import fs from 'node:fs';import path from 'node:path';"
    "import{fileURLToPath}from'node:url';\n"
    "const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');\n"
    "const c=JSON.parse(fs.readFileSync(path.join(root,'.work/server.json')));\n"
    "http.createServer((q,s)=>{s.setHeader('Content-Type','application/json');"
    "s.end(JSON.stringify(q.url==='/health'?{app:'minimal-editor-v0',pid:process.pid}:"
    "{app:'minimal-editor-v0',protocol:4}))}).listen(c.port,'127.0.0.1')\n")


def make_tree(folder, name, port, powershell=False, launcher=False, token=None):
    """An isolated copy of the app: own port, own Edge profile (.work/edge-profile), own data."""
    tree = folder / name
    files = list(ROUTE_FILES) + (list(POWERSHELL_FILES) if powershell else [])
    if launcher:
        assert (ROOT / "build/launcher.exe").is_file(), "Build first: pwsh scripts/build-launcher.ps1"
        files.append("build/launcher.exe")
    for relative in files:
        target = tree / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    (tree / ".work").mkdir()
    (tree / "data").mkdir()
    (tree / "data/web.txt").write_text("isolated draft", encoding="utf-8")
    (tree / ".work/server.json").write_text(json.dumps({"port": port, "token": token or "edge-desktop-" + name}),
                                            encoding="utf-8")
    return tree


def server_pid(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
            return json.load(response)["pid"]
    except OSError:
        return None


def stop_server(port):
    pid = server_pid(port)
    if pid:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def start_app(tree):
    """The real Start-menu entry point, hidden."""
    return subprocess.Popen(["wscript.exe", str(tree / "scripts/app.vbs")], creationflags=subprocess.CREATE_NO_WINDOW)


def finish(process, seconds=40):
    until = time.monotonic() + seconds
    while process.poll() is None:
        assert not gui.console_windows_visible(), "A console window appeared during launch"
        assert time.monotonic() < until, "launch did not finish"
        time.sleep(0.01)
    return process.returncode


def close_editors(profiles):
    for hwnd, _ in gui.edge_editor_windows():
        gui.post_message(hwnd, 0x0010, 0, 0)
    gui.eventually(lambda: not gui.edge_editor_windows(), "Owned editor windows did not close")
    for profile in profiles:
        gui.eventually(lambda: gui.edge_process_count(profile) == 0, "Edge did not exit", seconds=20)


def restored_window_still_launches_maximized(app, port, token):
    """A profile that last closed a normal-sized window (the user restored the window down and closed it)
    must still open the next launch maximized: --start-maximized has to win over the remembered placement.
    The plain window, started without the flag, is also the control for gui.maximized: without it the
    maximized assertions would pass whatever the launcher does."""
    profile = app / ".work/edge-profile"
    edge = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
    assert not gui.edge_editor_windows(), "Expected no editor window"
    subprocess.Popen([edge, "--disable-gpu", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
                      f"--app=http://127.0.0.1:{port}/editor#{token}"],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    plain = gui.eventually(lambda: next((w[0] for w in gui.edge_editor_windows()), None), "The plain window did not open")
    # The profile remembers the earlier maximized window, so bring this one down to a normal size first.
    gui.show_window(plain, 9)  # SW_RESTORE
    gui.eventually(lambda: not gui.maximized(plain), "The control window did not leave the maximized state",
                   detail=lambda: gui.window_geometry(plain))
    gui.checked(gui.post_message(plain, 0x0010, 0, 0))
    gui.eventually(lambda: gui.edge_process_count(str(profile)) == 0, "Edge did not exit", seconds=20)
    assert finish(start_app(app)) == 0
    windows = gui.edge_editor_windows()
    assert len(windows) == 1, windows
    gui.eventually(lambda: gui.maximized(windows[0][0]), "The launch after a normal-sized window was not maximized",
                   detail=lambda: gui.window_geometry(windows[0][0]))


def launcher_routes(folder):
    """build/launcher.exe: concurrency, restore, profile isolation, protocol upgrade, failure report."""
    node = shutil.which("node")
    trees = {"exe-app": 43131, "other-app": 43132, "upgrade-app": 43133, "fail-app": 43134}
    # A space in the path exercises quoting through VBS, launcher.exe, node and Edge's arguments.
    app = make_tree(folder, "exe app", 43131, launcher=True, token="edge-desktop-exe-app")
    other = make_tree(folder, "other-app", 43132, launcher=True)
    profiles = [str(app / ".work/edge-profile"), str(other / ".work/edge-profile")]
    old = None
    try:
        # Cold start, two launches at once: one window. (These trees have no PowerShell scripts,
        # so a silent fall-back to the PowerShell route would fail here.)
        launches = [start_app(app), start_app(app)]
        assert [finish(p) for p in launches] == [0, 0]
        time.sleep(1.5)  # a duplicate window would have appeared by now
        windows = gui.edge_editor_windows()
        assert len(windows) == 1, windows
        handle = windows[0][0]
        assert server_pid(43131), "The launcher did not start the server"
        assert not (app / ".work/launch.log").exists()
        gui.eventually(lambda: gui.maximized(handle), "The launcher did not open the editor maximized",
                       detail=lambda: gui.window_geometry(handle))
        # A minimized window is restored, not duplicated.
        gui.show_window(handle, 6)
        gui.eventually(lambda: gui.iconic(handle), "Owned test window did not minimize")
        assert finish(start_app(app)) == 0
        gui.eventually(lambda: not gui.iconic(handle), "Launcher did not restore the minimized window")
        assert [w[0] for w in gui.edge_editor_windows()] == [handle]
        # Another tree's window (same title, different profile) is not ours: it opens its own.
        assert finish(start_app(other)) == 0
        assert len(gui.edge_editor_windows()) == 2, gui.edge_editor_windows()
        assert handle in [w[0] for w in gui.edge_editor_windows()]
        close_editors(profiles)
        restored_window_still_launches_maximized(app, 43131, "edge-desktop-exe-app")
        close_editors(profiles)
        # A leftover server of an older protocol with no window is replaced (via the PowerShell route).
        upgrade = make_tree(folder, "upgrade-app", 43133, powershell=True, launcher=True)
        profiles.append(str(upgrade / ".work/edge-profile"))
        real = (upgrade / "scripts/server.mjs").read_text(encoding="utf-8")
        (upgrade / "scripts/server.mjs").write_text(OLD_SERVER, encoding="utf-8")
        old = subprocess.Popen([node, str(upgrade / "scripts/server.mjs")], creationflags=subprocess.CREATE_NO_WINDOW,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        gui.eventually(lambda: server_pid(43133) == old.pid, "Old-protocol server did not start")
        (upgrade / "scripts/server.mjs").write_text(real, encoding="utf-8")
        assert finish(start_app(upgrade)) == 0
        assert old.wait(timeout=10) is not None
        assert server_pid(43133) not in (None, old.pid), "Old server was not replaced"
        request = urllib.request.Request("http://127.0.0.1:43133/api/status",
                                         headers={"Authorization": "Bearer edge-desktop-upgrade-app"})
        with urllib.request.urlopen(request, timeout=3) as response:
            assert json.load(response)["protocol"] == 5
        assert len(gui.edge_editor_windows()) == 1
        close_editors(profiles)
        # A server that cannot start: the user sees a message box and .work/launch.log has the reason.
        broken = make_tree(folder, "fail-app", 43134, launcher=True)
        (broken / "scripts/server.mjs").write_text("throw new Error('boom-for-test');\n", encoding="utf-8")
        failing = start_app(broken)
        dialog = gui.eventually(lambda: next((w for w in gui.windows() if w["class"] == "#32770" and w["visible"]), None),
                                "No message box for a failed launch", seconds=20)
        gui.checked(gui.post_message(dialog["hwnd"], 0x0010, 0, 0))
        assert finish(failing) == 1
        assert "Local server failed" in (broken / ".work/launch.log").read_text(encoding="utf-8")
        assert "boom-for-test" in (broken / ".work/server.log").read_text(encoding="utf-8")
        assert not gui.edge_editor_windows() and not server_pid(43134)
        assert not any(w["class"] == "#32770" for w in gui.windows())
    finally:
        if old and old.poll() is None:
            old.kill()
        for port in trees.values():
            stop_server(port)
    return {"launcher_concurrent_launches_created_one_window": True, "launcher_restored_minimized_window": True,
            "launcher_ignored_other_profile": True, "launcher_replaced_old_protocol_server": True,
            "launcher_reported_failed_start": True, "no_console_window_seen": True}


def child(folder, expected_desktop):
    desktop_name = C.create_unicode_buffer(256)
    size = W.DWORD()
    gui.checked(gui.get_object_info(gui.get_thread_desktop(gui.get_thread_id()), 2,
                                   desktop_name, C.sizeof(desktop_name), C.byref(size)))
    assert desktop_name.value == expected_desktop, "Refusing GUI test outside owned desktop"
    node = shutil.which("node")
    assert node, "Node not found"
    edge = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
    assert edge.is_file(), "Existing Edge not found"
    # The PowerShell route: no build/launcher.exe in this tree, as right after a clone.
    isolated = make_tree(folder, "app", 43130, powershell=True, token="edge-desktop-test-token")
    profile = isolated / ".work/edge-profile"
    counter = folder / "launches.txt"
    fixture = folder / "bootstrap.mjs"
    fixture.write_text(
        "import fs from 'node:fs';\n"
        + f"fs.appendFileSync({json.dumps(str(counter))},'launch\\n');\n"
        + f"await import({json.dumps((isolated / 'scripts/bootstrap.mjs').as_uri())});\n",
        encoding="utf-8")
    powershell = ["pwsh.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    launch = powershell + [str(isolated / "scripts/launch-editor.ps1"), "-BootstrapScript", str(fixture),
                           "-ProfilePath", str(profile), "-Title", "minimal-editor", "-NoLegacyTitle"]
    sequence = 0

    def spawn(command):
        nonlocal sequence
        sequence += 1
        output = folder / f"process-{sequence}-stdout.txt"
        errors = folder / f"process-{sequence}-stderr.txt"
        # Detached browser/helper descendants can inherit pipe handles. Waiting
        # for the launcher PID plus file output does not wait for their EOF.
        with output.open("wb") as out, errors.open("wb") as err:
            process = subprocess.Popen(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                                       stdout=out, stderr=err)
        process.test_output, process.test_errors = output, errors
        return process

    def completed(process):
        process.wait(timeout=35)
        output = process.test_output.read_text(encoding="utf-8", errors="replace")
        errors = process.test_errors.read_text(encoding="utf-8", errors="replace")
        assert process.returncode == 0, errors + output
        return json.loads(output)

    # The two first launches race before any window exists. The named mutex
    # must ensure only one reaches bootstrap and the other restores that HWND.
    first = spawn(launch)
    second = spawn(launch)
    results = [completed(first), completed(second)]
    assert sorted(result["reused"] for result in results) == [False, True], results
    handle = results[0]["handle"]
    assert handle and results[1]["handle"] == handle, results
    assert counter.read_text() == "launch\n", "Duplicate browser launch"
    gui.eventually(lambda: gui.maximized(handle), "The PowerShell route did not open the editor maximized",
                   detail=lambda: gui.window_geometry(handle))
    with urllib.request.urlopen("http://127.0.0.1:43130/health", timeout=3) as response:
        assert json.load(response)["app"] == "minimal-editor-v0", "Real server was not started"

    def probe(wanted_profile=profile, title="minimal-editor"):
        command = powershell + [str(isolated / "scripts/focus-editor.ps1"), "-ProfilePath", str(wanted_profile),
                                "-Title", title, "-ProbeOnly", "-NoLegacyTitle"]
        return completed(spawn(command))

    assert probe()["handle"] == handle
    assert not probe(folder / "unrelated-profile")["found"], "Matched an unrelated profile"
    assert not probe(title="Unrelated application")["found"], "Matched an unrelated title"
    gui.show_window(handle, 6)
    gui.eventually(lambda: gui.iconic(handle), "Owned test window did not minimize")
    assert probe()["handle"] == handle
    assert gui.iconic(handle), "Probe unexpectedly restored the window"
    reopened = completed(spawn(launch))
    assert reopened["reused"] and reopened["handle"] == handle, reopened
    gui.eventually(lambda: not gui.iconic(handle), "Launcher did not restore minimized owned window")
    assert counter.read_text() == "launch\n"
    # The default (Start menu) entry point invokes the same launcher hidden.
    # Exercise that route too without touching the real profile.
    gui.show_window(handle, 6)
    gui.eventually(lambda: gui.iconic(handle), "Owned test window did not minimize again")
    app = spawn(["wscript.exe", str(isolated / "scripts/app.vbs")])
    app.wait(timeout=20)
    assert app.returncode == 0
    gui.eventually(lambda: not gui.iconic(handle), "app.vbs did not restore owned window")
    assert probe()["handle"] == handle
    assert not any(window["class"] == "#32770" for window in gui.windows()), "Unexpected launch error dialog"
    assert (isolated / "data/web.txt").read_text(encoding="utf-8") == "isolated draft"
    gui.checked(gui.post_message(handle, 0x0010, 0, 0))
    close_editors([str(profile)])
    stop_server(43130)
    launcher = launcher_routes(folder)
    return {"passed": True, "desktop": desktop_name.value, **launcher,
            "concurrent_launches_created_one_window": True, "reopen_restored_same_window": True,
            "unrelated_profile_and_title_ignored": True, "probe_did_not_restore_window": True,
            "actual_bootstrap_started_server": True, "default_app_vbs_restored_same_window": True}


def parent():
    (ROOT / ".work").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="edge-desktop-", dir=ROOT / ".work"))
    name = "MinimalEditorEdgeTest_" + uuid.uuid4().hex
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
        command = C.create_unicode_buffer(subprocess.list2cmdline(
            [sys.executable, str(Path(__file__).resolve()), "--child", str(folder), name]))
        gui.checked(gui.create_process(sys.executable, command, None, None, False,
                                       0x08000004, None, str(ROOT), C.byref(si), C.byref(pi)))
        gui.checked(gui.assign_job(job, pi.process))
        assigned = True
        if gui.resume(pi.thread) == 0xFFFFFFFF:
            raise C.WinError(C.get_last_error())
        assert gui.wait(pi.process, 300000) == 0, "Private desktop launcher test timed out"
        code = W.DWORD()
        gui.checked(gui.get_exit(pi.process, C.byref(code)))
        report = folder / "result.json"
        result = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {"exit_code": code.value}
        print(json.dumps({**result, "report": str(report)}, ensure_ascii=False))
        assert code.value == 0 and result.get("passed"), result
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
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        folder = Path(sys.argv[2])
        try:
            result = child(folder, sys.argv[3])
        except BaseException:
            result = {"passed": False, "error": traceback.format_exc()}
        (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.exit(0 if result["passed"] else 1)
    else:
        parent()
