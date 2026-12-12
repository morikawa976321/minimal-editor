//! Start-menu launcher for the browser edition: std-only Rust, no crates, no console.
//!
//! Does what launch-editor.ps1 + focus-editor.ps1 + bootstrap.mjs do on the common
//! paths (focus the open window / start the server / open Edge), without PowerShell:
//! its start-up, Add-Type and CIM queries were ~1.5 s of the ~2 s launch. Anything
//! unusual (no server.json, no Edge, a server of another protocol that bootstrap.mjs
//! must replace) is handed to launch-editor.ps1 unchanged, so the upgrade logic lives
//! in one place. Exit code 0 = a window is open; otherwise the reason is appended to
//! .work/launch.log and app.vbs shows a message box.
//! Build with scripts/build-launcher.ps1 → build/launcher.exe (git-ignored). Without
//! that file app.vbs runs launch-editor.ps1 as before.
#![cfg_attr(not(test), windows_subsystem = "windows")]
use std::{
    ffi::c_void,
    fs::{self, OpenOptions},
    io::{Read, Write},
    net::{SocketAddr, TcpStream},
    os::windows::process::CommandExt,
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    ptr,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

// Keep equal to the protocol in scripts/bootstrap.mjs (tests/launcher-source.test.mjs checks it).
const PROTOCOL: u32 = 5;
const TITLE: &str = "minimal-editor";
const DETACHED: u32 = 0x0000_0208; // DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: no console, outlives us
const NO_WINDOW: u32 = 0x0800_0000; // CREATE_NO_WINDOW

type Handle = *mut c_void;
type Hwnd = *mut c_void;

#[link(name = "user32", kind = "raw-dylib")]
extern "system" {
    fn EnumWindows(callback: unsafe extern "system" fn(Hwnd, isize) -> i32, data: isize) -> i32;
    fn GetClassNameW(hwnd: Hwnd, text: *mut u16, count: i32) -> i32;
    fn GetWindowTextW(hwnd: Hwnd, text: *mut u16, count: i32) -> i32;
    fn GetWindowThreadProcessId(hwnd: Hwnd, pid: *mut u32) -> u32;
    fn IsWindowVisible(hwnd: Hwnd) -> i32;
    fn IsIconic(hwnd: Hwnd) -> i32;
    fn ShowWindowAsync(hwnd: Hwnd, command: i32) -> i32;
    fn SetForegroundWindow(hwnd: Hwnd) -> i32;
}
#[link(name = "kernel32", kind = "raw-dylib")]
extern "system" {
    fn OpenProcess(access: u32, inherit: i32, pid: u32) -> Handle;
    fn CloseHandle(handle: Handle) -> i32;
    fn CreateMutexW(attributes: *const c_void, owner: i32, name: *const u16) -> Handle;
    fn WaitForSingleObject(handle: Handle, milliseconds: u32) -> u32;
    fn ReleaseMutex(handle: Handle) -> i32;
    fn LocalFree(memory: *mut c_void) -> *mut c_void;
}
#[link(name = "ntdll", kind = "raw-dylib")]
extern "system" {
    fn NtQueryInformationProcess(process: Handle, class: u32, info: *mut c_void, length: u32, returned: *mut u32) -> i32;
}
#[link(name = "shell32", kind = "raw-dylib")]
extern "system" {
    fn CommandLineToArgvW(command: *const u16, count: *mut i32) -> *mut *mut u16;
}

fn wide(text: &str) -> Vec<u16> {
    text.encode_utf16().chain(Some(0)).collect()
}

/// The profile path as Edge's --user-data-dir spells it, for comparison only.
fn normalized(path: &str) -> String {
    path.replace('/', "\\").trim_end_matches('\\').to_lowercase()
}

/// Full command line of a process we may query (Windows 8.1+, no PEB reading needed).
fn command_line(pid: u32) -> Option<Vec<u16>> {
    unsafe {
        let process = OpenProcess(0x1000, 0, pid); // PROCESS_QUERY_LIMITED_INFORMATION
        if process.is_null() {
            return None;
        }
        let mut buffer = vec![0u8; 8192];
        let result = loop {
            let mut needed = 0u32;
            let status = NtQueryInformationProcess(process, 60, buffer.as_mut_ptr().cast(), buffer.len() as u32, &mut needed);
            if status >= 0 {
                // UNICODE_STRING { u16 Length; u16 MaximumLength; PWSTR Buffer }, text stored after it.
                let length = ptr::read_unaligned(buffer.as_ptr().cast::<u16>()) as usize / 2;
                let text = ptr::read_unaligned(buffer.as_ptr().add(8).cast::<*const u16>());
                break Some(std::slice::from_raw_parts(text, length).to_vec());
            }
            // STATUS_INFO_LENGTH_MISMATCH / STATUS_BUFFER_TOO_SMALL
            if (status == 0xC000_0004u32 as i32 || status == 0xC000_0023u32 as i32) && needed as usize > buffer.len() {
                buffer.resize(needed as usize, 0);
                continue;
            }
            break None;
        };
        CloseHandle(process);
        result
    }
}

/// True when `pid` is an Edge process started with this profile (arguments parsed by
/// the Windows rules, as focus-editor.ps1 does).
fn owns_profile(pid: u32, profile: &str) -> bool {
    let Some(mut command) = command_line(pid) else { return false };
    command.push(0);
    let mut arguments: Vec<String> = Vec::new();
    unsafe {
        let mut count = 0i32;
        let list = CommandLineToArgvW(command.as_ptr(), &mut count);
        if list.is_null() {
            return false;
        }
        for index in 0..count as usize {
            let item = *list.add(index);
            let mut length = 0;
            while *item.add(length) != 0 {
                length += 1;
            }
            arguments.push(String::from_utf16_lossy(std::slice::from_raw_parts(item, length)));
        }
        LocalFree(list.cast());
    }
    let is_edge = arguments.first().is_some_and(|exe| exe.to_lowercase().ends_with("msedge.exe"));
    is_edge
        && arguments.iter().enumerate().skip(1).any(|(index, argument)| {
            let value = match argument.strip_prefix("--user-data-dir=") {
                Some(value) => Some(value),
                None if argument == "--user-data-dir" => arguments.get(index + 1).map(String::as_str),
                None => None,
            };
            value.is_some_and(|value| normalized(value) == profile)
        })
}

struct Search<'a> {
    profile: &'a str,
    found: Hwnd,
    checked: Vec<(u32, bool)>,
}

unsafe extern "system" fn visit(hwnd: Hwnd, data: isize) -> i32 {
    let search = &mut *(data as *mut Search);
    if IsWindowVisible(hwnd) == 0 {
        return 1;
    }
    let mut text = [0u16; 256];
    let length = GetClassNameW(hwnd, text.as_mut_ptr(), 64).max(0) as usize;
    if !text[..length].iter().copied().eq("Chrome_WidgetWin_1".encode_utf16()) {
        return 1;
    }
    let length = GetWindowTextW(hwnd, text.as_mut_ptr(), 256).max(0) as usize;
    let title = String::from_utf16_lossy(&text[..length]);
    if title.strip_suffix(" - Microsoft Edge").unwrap_or(&title) != TITLE {
        return 1;
    }
    let mut pid = 0u32;
    GetWindowThreadProcessId(hwnd, &mut pid);
    let owned = match search.checked.iter().find(|(known, _)| *known == pid) {
        Some((_, owned)) => *owned,
        None => {
            let owned = owns_profile(pid, search.profile);
            search.checked.push((pid, owned));
            owned
        }
    };
    if owned {
        search.found = hwnd;
        return 0;
    }
    1
}

fn find_editor(profile: &str) -> Option<Hwnd> {
    let mut search = Search { profile, found: ptr::null_mut(), checked: Vec::new() };
    unsafe { EnumWindows(visit, &mut search as *mut Search as isize) };
    (!search.found.is_null()).then_some(search.found)
}

/// Bring an existing window forward, restoring it first when minimized. A refusal by
/// Windows to change the foreground is not an error: never open a duplicate for it.
fn activate(hwnd: Hwnd) {
    unsafe {
        if IsIconic(hwnd) != 0 {
            ShowWindowAsync(hwnd, 9); // SW_RESTORE
        }
        SetForegroundWindow(hwnd);
    }
}

struct Lock(Handle);
impl Lock {
    fn acquire(profile: &str, milliseconds: u32) -> Result<Lock, String> {
        // FNV-1a of the profile path: launchers of different trees do not wait for each other.
        let hash = profile.bytes().fold(0xcbf2_9ce4_8422_2325u64, |hash, byte| (hash ^ byte as u64).wrapping_mul(0x0100_0000_01b3));
        let name = wide(&format!("Local\\minimal-editor-launcher-{hash:016x}"));
        unsafe {
            let handle = CreateMutexW(ptr::null(), 0, name.as_ptr());
            if handle.is_null() {
                return Err("Cannot create the launch lock.".into());
            }
            match WaitForSingleObject(handle, milliseconds) {
                0 | 0x80 => Ok(Lock(handle)), // WAIT_OBJECT_0 / WAIT_ABANDONED (a launcher was killed)
                _ => {
                    CloseHandle(handle);
                    Err("Another editor launch is still in progress.".into())
                }
            }
        }
    }
}
impl Drop for Lock {
    fn drop(&mut self) {
        unsafe {
            ReleaseMutex(self.0);
            CloseHandle(self.0);
        }
    }
}

enum Server {
    Down,
    Current,
    Other,
}

/// GET /api/status by hand over loopback TCP, as bootstrap.mjs does with fetch.
/// A listening loopback port accepts in well under a millisecond, but Windows reports a
/// refused connection only after ~2 s of retries; `connect_ms` bounds that wait.
fn server_status(port: u16, token: &str, connect_ms: u64) -> Server {
    let address = SocketAddr::from(([127, 0, 0, 1], port));
    let Ok(mut stream) = TcpStream::connect_timeout(&address, Duration::from_millis(connect_ms)) else { return Server::Down };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(1000)));
    let _ = stream.set_write_timeout(Some(Duration::from_millis(1000)));
    let request = format!("GET /api/status HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nAuthorization: Bearer {token}\r\nConnection: close\r\n\r\n");
    let mut reply = String::new();
    if stream.write_all(request.as_bytes()).is_err() || stream.read_to_string(&mut reply).is_err() {
        return Server::Down;
    }
    if !reply.starts_with("HTTP/1.1 200") || !reply.contains("\"app\":\"minimal-editor-v0\"") {
        return Server::Down;
    }
    let protocol = reply.split("\"protocol\":").nth(1).map(|rest| rest.chars().take_while(char::is_ascii_digit).collect::<String>());
    match protocol.and_then(|digits| digits.parse::<u32>().ok()) {
        Some(PROTOCOL) => Server::Current,
        _ => Server::Other,
    }
}

/// `"key": value` in the flat JSON written by bootstrap.mjs; None for anything unexpected.
fn json_field<'a>(json: &'a str, key: &str) -> Option<&'a str> {
    let rest = json.split(&format!("\"{key}\"")).nth(1)?.trim_start().strip_prefix(':')?.trim_start();
    match rest.strip_prefix('"') {
        Some(quoted) => quoted.split('"').next(),
        None => rest.split(|c: char| c == ',' || c == '}' || c.is_whitespace()).next(),
    }
}

fn read_config(path: &Path) -> Option<(u16, String)> {
    let json = fs::read_to_string(path).ok()?;
    let port = json_field(&json, "port")?.parse().ok()?;
    let token = json_field(&json, "token")?;
    // The token goes into a header and a URL unescaped; hex in practice, anything else -> PowerShell route.
    let safe = !token.is_empty() && token.chars().all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_');
    safe.then(|| (port, token.to_string()))
}

fn start_server(root: &Path, work: &Path) -> Result<Child, String> {
    let log = OpenOptions::new().create(true).append(true).open(work.join("server.log")).map_err(|e| format!("Cannot open server.log: {e}"))?;
    let errors = log.try_clone().map_err(|e| e.to_string())?;
    Command::new("node.exe")
        .arg(root.join("scripts").join("server.mjs"))
        .current_dir(root)
        .stdin(Stdio::null())
        .stdout(log)
        .stderr(errors)
        .creation_flags(DETACHED)
        .spawn()
        .map_err(|e| format!("Cannot start node.exe: {e}"))
}

fn open_edge(edge: &Path, profile: &Path, port: u16, token: &str) -> Result<(), String> {
    Command::new(edge)
        // The last two keep this profile a bare local one. Without --disable-component-update Edge downloads
        // its own ML models and caches into it (50MB in the first minute, hundreds of MB over weeks).
        // Without --disable-features=msImplicitSignin Edge signs the profile in with the Windows account and
        // syncs the user's extensions, passwords and history into it. With both a fresh profile stays ~13MB.
        .args([
            "--disable-gpu",
            "--start-fullscreen",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-component-update",
            "--disable-features=msImplicitSignin",
        ])
        .arg(format!("--user-data-dir={}", profile.display()))
        .arg(format!("--app=http://127.0.0.1:{port}/editor#{token}"))
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(DETACHED)
        .spawn()
        .map(drop)
        .map_err(|e| format!("Cannot start Edge: {e}"))
}

/// The whole PowerShell route, unchanged; its exit status becomes ours.
fn powershell_route(root: &Path) -> Result<i32, String> {
    let status = Command::new("pwsh.exe")
        .args(["-NoProfile", "-ExecutionPolicy", "Bypass", "-File"])
        .arg(root.join("scripts").join("launch-editor.ps1"))
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(NO_WINDOW)
        .status()
        .map_err(|e| format!("Cannot start pwsh.exe: {e}"))?;
    Ok(status.code().unwrap_or(1))
}

fn run() -> Result<i32, String> {
    let exe = std::env::current_exe().map_err(|e| e.to_string())?;
    let root = exe.parent().and_then(Path::parent).ok_or("Launcher is not inside <repo>\\build.")?.to_path_buf();
    let work = root.join(".work");
    let profile_path = work.join("edge-profile");
    let profile = normalized(&profile_path.to_string_lossy());
    let _lock = Lock::acquire(&profile, 20_000)?;
    if let Some(hwnd) = find_editor(&profile) {
        activate(hwnd);
        return Ok(0);
    }
    let edge = PathBuf::from(std::env::var_os("ProgramFiles(x86)").unwrap_or_else(|| "C:\\Program Files (x86)".into()))
        .join("Microsoft\\Edge\\Application\\msedge.exe");
    let config = read_config(&work.join("server.json"));
    let (Some((port, token)), true) = (config, edge.is_file() && root.join("scripts").join("server.mjs").is_file()) else {
        return powershell_route(&root);
    };
    match server_status(port, &token, 30) {
        Server::Current => {}
        Server::Other => return powershell_route(&root),
        Server::Down => {
            let mut server = start_server(&root, &work)?;
            let until = Instant::now() + Duration::from_secs(5);
            loop {
                if matches!(server_status(port, &token, 30), Server::Current) {
                    break;
                }
                // A server that exited (syntax error, port already taken) will never answer;
                // a last patient look covers another server having won the port.
                let exited = server.try_wait().map_err(|e| e.to_string())?.is_some();
                if (exited && !matches!(server_status(port, &token, 1000), Server::Current)) || Instant::now() >= until {
                    return Err("Local server failed; see .work/server.log".into());
                }
                std::thread::sleep(Duration::from_millis(8));
            }
        }
    }
    open_edge(&edge, &profile_path, port, &token)?;
    // Keep the launch lock until the next launcher can find this window.
    let until = Instant::now() + Duration::from_secs(15);
    while Instant::now() < until {
        if find_editor(&profile).is_some() {
            return Ok(0);
        }
        std::thread::sleep(Duration::from_millis(8));
    }
    Err("The editor window did not open in time.".into())
}

/// `2026-12-07T01:02:03.456Z`, without a date crate.
fn timestamp() -> String {
    format_time(SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default())
}

fn format_time(elapsed: Duration) -> String {
    let days = (elapsed.as_secs() / 86_400) as i64;
    let seconds = elapsed.as_secs() % 86_400;
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let day_of_era = z.rem_euclid(146_097);
    let year_of_era = (day_of_era - day_of_era / 1460 + day_of_era / 36_524 - day_of_era / 146_096) / 365;
    let day_of_year = day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let shifted_month = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * shifted_month + 2) / 5 + 1;
    let month = if shifted_month < 10 { shifted_month + 3 } else { shifted_month - 9 };
    let year = year_of_era + era * 400 + i64::from(month <= 2);
    format!(
        "{year:04}-{month:02}-{day:02}T{:02}:{:02}:{:02}.{:03}Z",
        seconds / 3600,
        seconds % 3600 / 60,
        seconds % 60,
        elapsed.subsec_millis()
    )
}

fn log_failure(message: &str) {
    let Ok(exe) = std::env::current_exe() else { return };
    let Some(root) = exe.parent().and_then(Path::parent) else { return };
    let work = root.join(".work");
    let _ = fs::create_dir_all(&work);
    if let Ok(mut log) = OpenOptions::new().create(true).append(true).open(work.join("launch.log")) {
        let _ = writeln!(log, "{} launcher.exe: {message}", timestamp());
    }
}

fn main() {
    let outcome = std::panic::catch_unwind(run).unwrap_or_else(|_| Err("Launcher panicked.".into()));
    let code = match outcome {
        Ok(code) => code,
        Err(message) => {
            log_failure(&message);
            1
        }
    };
    std::process::exit(code);
}

#[cfg(test)]
#[path = "launcher_tests.rs"]
mod tests;
