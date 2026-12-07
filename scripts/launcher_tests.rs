// Unit tests for launcher.rs, compiled into it only by `rustc --test scripts/launcher.rs`
// (see scripts/test.ps1). The window logic is covered by tests/edge_desktop.py instead.
use super::*;
use std::net::TcpListener;

#[test]
fn log_timestamps_are_utc_iso() {
    let at = |seconds: u64, millis: u32| format_time(Duration::new(seconds, millis * 1_000_000));
    assert_eq!(at(0, 0), "1970-01-01T00:00:00.000Z");
    assert_eq!(at(1_796_605_323, 456), "2026-12-07T01:02:03.456Z");
    assert_eq!(at(1_835_481_599, 999), "2028-02-29T23:59:59.999Z"); // leap day
    assert_eq!(at(4_107_542_400, 0), "2100-03-01T00:00:00.000Z"); // 2100 is not a leap year
}

#[test]
fn config_is_read_from_the_json_bootstrap_writes() {
    let folder = std::env::temp_dir().join(format!("launcher-test-{}", std::process::id()));
    fs::create_dir_all(&folder).unwrap();
    let read = |json: &str| {
        let path = folder.join("server.json");
        fs::write(&path, json).unwrap();
        read_config(&path)
    };
    let written = "{\n  \"port\": 43127,\n  \"token\": \"0a1b2c\",\n  \"pythonw\": \"C:\\\\x\\\\pythonw.exe\"\n}";
    assert_eq!(read(written), Some((43127, "0a1b2c".to_string())));
    assert_eq!(read(r#"{"token":"edge-test_1","port":43130}"#), Some((43130, "edge-test_1".to_string())));
    assert_eq!(read(r#"{"port": 43127}"#), None);
    assert_eq!(read(r#"{"port": "x", "token": "t"}"#), None);
    assert_eq!(read(r#"{"port": 99999, "token": "t"}"#), None);
    assert_eq!(read(r#"{"port": 1, "token": ""}"#), None);
    // Characters that would break the header or the URL send the launch to PowerShell instead.
    assert_eq!(read(r#"{"port": 1, "token": "a b"}"#), None);
    assert_eq!(read(r#"{"port": 1, "token": "a\"b"}"#), None);
    assert_eq!(read_config(&folder.join("missing.json")), None);
    fs::remove_dir_all(&folder).unwrap();
}

#[test]
fn profile_paths_compare_the_way_edge_spells_them() {
    assert_eq!(normalized("C:/Repo/.work/edge-profile/"), r"c:\repo\.work\edge-profile");
    assert_eq!(normalized(r"C:\REPO\.work\edge-profile"), normalized(r"c:\repo\.work\edge-profile\"));
}

/// Serve one canned reply on a free loopback port.
fn serve_once(reply: &'static str) -> u16 {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let port = listener.local_addr().unwrap().port();
    std::thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        let mut buffer = [0u8; 1024];
        let length = stream.read(&mut buffer).unwrap();
        let request = String::from_utf8_lossy(&buffer[..length]);
        assert!(request.starts_with("GET /api/status HTTP/1.1\r\n"));
        assert!(request.contains("Authorization: Bearer tok\r\n"));
        assert!(request.contains(&format!("Host: 127.0.0.1:{port}\r\n")));
        stream.write_all(reply.as_bytes()).unwrap();
    });
    port
}

#[test]
fn server_status_tells_current_other_and_down_apart() {
    let current = serve_once("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{\"app\":\"minimal-editor-v0\",\"protocol\":5}");
    assert!(matches!(server_status(current, "tok", 1000), Server::Current));
    let older = serve_once("HTTP/1.1 200 OK\r\n\r\n{\"app\":\"minimal-editor-v0\",\"protocol\":4}");
    assert!(matches!(server_status(older, "tok", 1000), Server::Other));
    let legacy = serve_once("HTTP/1.1 200 OK\r\n\r\n{\"app\":\"minimal-editor-v0\"}");
    assert!(matches!(server_status(legacy, "tok", 1000), Server::Other));
    let unauthorized = serve_once("HTTP/1.1 401 Unauthorized\r\n\r\n{\"error\":\"Unauthorized\"}");
    assert!(matches!(server_status(unauthorized, "tok", 1000), Server::Down));
    let stranger = serve_once("HTTP/1.1 200 OK\r\n\r\n{\"app\":\"something-else\",\"protocol\":5}");
    assert!(matches!(server_status(stranger, "tok", 1000), Server::Down));
}

#[test]
fn a_closed_port_is_down_within_the_connect_bound() {
    let port = TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap().port(); // listener dropped
    let started = Instant::now();
    assert!(matches!(server_status(port, "tok", 30), Server::Down));
    // Windows alone takes ~2 s to report a refused connection.
    assert!(started.elapsed() < Duration::from_millis(500), "{:?}", started.elapsed());
}
