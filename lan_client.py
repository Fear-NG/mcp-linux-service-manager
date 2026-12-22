#!/usr/bin/env python3
"""
MCP Linux Service Manager - Companion LAN Demo Client
Standalone lightweight HTTP client viewer (default port 8081) that monitors
the main server over LAN and dynamically adapts its UI to every server state
and demo scenario:
  - Normal / Running  : Emerald healthy monitor
  - Demo Crash / Fail : Red alert mode highlighting failed services
  - Action / Demo Run : Live event banner + timeline feed
  - Server Offline    : Disconnected mode with automatic reconnect
"""

import argparse
import http.server
import json
import socket
import socketserver
from urllib.parse import urlparse


def detect_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def build_html(default_server_url: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LAN Demo Client — MCP Service Monitor</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg: #0b1220;
    --card: #131c2e;
    --border: rgba(148, 163, 184, 0.2);
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #34d399;
    --accent-soft: rgba(52, 211, 153, 0.14);
    --glow: rgba(52, 211, 153, 0.35);
  }}
  body[data-mode="running"] {{
    --bg: #091512;
    --card: #10241e;
    --border: rgba(52, 211, 153, 0.35);
    --accent: #34d399;
    --accent-soft: rgba(52, 211, 153, 0.14);
    --glow: rgba(52, 211, 153, 0.35);
  }}
  body[data-mode="degraded"] {{
    --bg: #1c0c10;
    --card: #2c141a;
    --border: rgba(248, 113, 113, 0.55);
    --accent: #f87171;
    --accent-soft: rgba(248, 113, 113, 0.16);
    --glow: rgba(248, 113, 113, 0.45);
  }}
  body[data-mode="offline"] {{
    --bg: #141418;
    --card: #1f1f26;
    --border: rgba(251, 191, 36, 0.45);
    --accent: #fbbf24;
    --accent-soft: rgba(251, 191, 36, 0.14);
    --glow: rgba(251, 191, 36, 0.3);
  }}
  @keyframes pulse {{
    0% {{ transform: scale(1); opacity: 1; }}
    50% {{ transform: scale(1.25); opacity: 0.45; }}
    100% {{ transform: scale(1); opacity: 1; }}
  }}
  @keyframes flash-border {{
    0%, 100% {{ box-shadow: 0 0 0 0 rgba(248, 113, 113, 0.35), 0 12px 35px rgba(0,0,0,0.35); }}
    50% {{ box-shadow: 0 0 28px 2px rgba(248, 113, 113, 0.45), 0 12px 35px rgba(0,0,0,0.35); }}
  }}
  body {{
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    padding: 1.75rem 1rem;
    transition: background 0.4s ease, color 0.3s ease;
  }}
  .container {{
    max-width: 1020px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }}
  .topbar {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.15rem 1.5rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    transition: all 0.4s ease;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .brand h1 {{
    font-size: 1.35rem;
    font-weight: 800;
    letter-spacing: -0.2px;
  }}
  .tag {{
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    padding: 3px 9px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
    border: 1px solid var(--border);
  }}
  .target-form {{
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
  }}
  .target-form input {{
    background: rgba(0,0,0,0.35);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 7px 12px;
    border-radius: 8px;
    font-family: monospace;
    font-size: 0.85rem;
    width: 240px;
    outline: none;
  }}
  .btn {{
    background: var(--accent);
    color: #0b1220;
    border: none;
    padding: 7px 14px;
    border-radius: 8px;
    font-weight: 700;
    font-size: 0.83rem;
    cursor: pointer;
    transition: filter 0.15s;
  }}
  .btn:hover {{ filter: brightness(1.1); }}
  .hero {{
    background: var(--card);
    border: 2px solid var(--border);
    border-radius: 20px;
    padding: 2rem 1.75rem;
    text-align: center;
    box-shadow: 0 12px 35px rgba(0,0,0,0.35);
    transition: all 0.4s ease;
  }}
  body[data-mode="degraded"] .hero {{
    animation: flash-border 2s infinite;
  }}
  .hero-dot {{
    width: 16px;
    height: 16px;
    border-radius: 50%;
    display: inline-block;
    background: var(--accent);
    box-shadow: 0 0 16px var(--glow);
    animation: pulse 1.8s infinite;
    margin-right: 10px;
    vertical-align: middle;
  }}
  .hero-status {{
    font-size: 2.1rem;
    font-weight: 900;
    color: var(--accent);
    letter-spacing: 0.8px;
    margin-bottom: 0.4rem;
  }}
  .hero-sub {{
    font-size: 1rem;
    color: var(--muted);
    max-width: 680px;
    margin: 0 auto;
  }}
  .demo-banner {{
    margin-top: 1.1rem;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 16px;
    border-radius: 999px;
    background: var(--accent-soft);
    border: 1px solid var(--border);
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--text);
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1rem;
  }}
  .stat {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    transition: all 0.4s ease;
  }}
  .stat-label {{
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    color: var(--muted);
    font-weight: 700;
    margin-bottom: 6px;
  }}
  .stat-val {{
    font-size: 1.1rem;
    font-weight: 800;
    color: var(--text);
    word-break: break-word;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.35rem 1.5rem;
    transition: all 0.4s ease;
  }}
  .panel h3 {{
    font-size: 1rem;
    margin-bottom: 0.8rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}
  pre {{
    background: rgba(0, 0, 0, 0.4);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 0.95rem 1.1rem;
    font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace;
    font-size: 0.84rem;
    overflow-x: auto;
    line-height: 1.55;
    color: var(--text);
  }}
  .timeline {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 220px;
    overflow-y: auto;
  }}
  .event {{
    display: flex;
    gap: 10px;
    align-items: baseline;
    font-size: 0.86rem;
    padding: 7px 10px;
    border-radius: 8px;
    background: rgba(0,0,0,0.28);
    border-left: 3px solid var(--accent);
  }}
  .event.ev-err {{ border-left-color: #f87171; }}
  .event.ev-warn {{ border-left-color: #fbbf24; }}
  .event.ev-ok {{ border-left-color: #34d399; }}
  .ev-time {{
    font-family: monospace;
    font-size: 0.78rem;
    color: var(--muted);
    white-space: nowrap;
  }}
  .footer {{
    text-align: center;
    font-size: 0.8rem;
    color: var(--muted);
    padding: 0.5rem 0;
  }}
  .footer a {{ color: var(--accent); text-decoration: none; font-weight: 700; }}
  @media (max-width: 820px) {{
    .grid {{ grid-template-columns: repeat(2, 1fr); }}
    .hero-status {{ font-size: 1.55rem; }}
  }}
  @media (max-width: 520px) {{
    .grid {{ grid-template-columns: 1fr; }}
    .target-form input {{ width: 100%; }}
  }}
</style>
</head>
<body data-mode="offline">
<div class="container">
  <div class="topbar">
    <div class="brand">
      <span style="font-size:1.5rem;">📺</span>
      <h1>LAN Demo Client</h1>
      <span class="tag">LIVE MONITOR</span>
    </div>
    <form class="target-form" onsubmit="event.preventDefault(); applyTarget();">
      <input id="server_url" type="text" value="{default_server_url}" placeholder="http://192.168.56.129:8080">
      <button type="submit" class="btn">Kết nối</button>
    </form>
  </div>

  <div class="hero">
    <div class="hero-status">
      <span class="hero-dot"></span><span id="hero_title">ĐANG KẾT NỐI SERVER...</span>
    </div>
    <p id="hero_sub" class="hero-sub">Đang đồng bộ trạng thái từ server chính qua mạng LAN...</p>
    <div id="demo_banner" class="demo-banner">
      <span>🎯</span><span id="demo_text">Chưa có sự kiện demo nào</span>
    </div>
  </div>

  <div class="grid">
    <div class="stat">
      <div class="stat-label">Trạng thái OS</div>
      <div id="st_os" class="stat-val">--</div>
    </div>
    <div class="stat">
      <div class="stat-label">Uptime</div>
      <div id="st_uptime" class="stat-val">--</div>
    </div>
    <div class="stat">
      <div class="stat-label">CPU Load</div>
      <div id="st_load" class="stat-val">--</div>
    </div>
    <div class="stat">
      <div class="stat-label">Đồng bộ gần nhất</div>
      <div id="st_sync" class="stat-val">--:--:--</div>
    </div>
  </div>

  <div class="panel">
    <h3>
      <span>🚨 Trạng thái dịch vụ lỗi</span>
      <span id="failed_tag" class="tag">Waiting</span>
    </h3>
    <pre id="st_failed">Đang chờ dữ liệu từ server chính...</pre>
  </div>

  <div class="panel">
    <h3><span>📊 Bộ nhớ hệ thống</span></h3>
    <pre id="st_mem">--</pre>
  </div>

  <div class="panel">
    <h3>
      <span>🕒 Nhật ký chuyển trạng thái trực tiếp</span>
      <button type="button" class="btn" style="padding:4px 10px;font-size:0.75rem;" onclick="clearTimeline()">Xóa log</button>
    </h3>
    <div id="timeline" class="timeline"></div>
  </div>

  <div class="footer">
    Client phụ hiển thị trạng thái theo thời gian thực qua LAN •
    <a id="open_main_link" href="{default_server_url}" target="_blank">Mở Dashboard Server chính ↗</a>
  </div>
</div>

<script>
let targetUrl = "{default_server_url}".replace(/\\/+$/, "");
let prevMode = null;
let prevFailed = null;
let prevEventKey = null;

function nowTime() {{
  return new Date().toLocaleTimeString('vi-VN', {{ hour12: false }});
}}

function addEvent(msg, cls = "ev-ok") {{
  const box = document.getElementById("timeline");
  const row = document.createElement("div");
  row.className = "event " + cls;
  row.innerHTML = `<span class="ev-time">${{nowTime()}}</span><span>${{msg}}</span>`;
  box.prepend(row);
  while (box.children.length > 25) box.removeChild(box.lastChild);
}}

function clearTimeline() {{
  document.getElementById("timeline").innerHTML = "";
}}

function applyTarget() {{
  const val = document.getElementById("server_url").value.trim().replace(/\\/+$/, "");
  if (!val) return;
  targetUrl = val;
  document.getElementById("open_main_link").href = targetUrl;
  prevMode = null;
  prevEventKey = null;
  addEvent("Chuyển mục tiêu giám sát sang " + targetUrl, "ev-warn");
  pollServer();
}}

function describeAction(action, service) {{
  if (!action || action === "idle") return "Đang chờ thao tác demo từ server chính...";
  const map = {{
    "diagnose": "🔍 Đang chạy DEMO CHẨN ĐOÁN",
    "start": "▶ Vừa khởi động dịch vụ",
    "stop": "⏹ Vừa dừng dịch vụ",
    "restart": "🔄 Vừa khởi động lại dịch vụ",
    "reload": "🔁 Vừa nạp lại cấu hình",
    "status": "ℹ Vừa kiểm tra trạng thái",
    "reset-failed": "🧹 Vừa khôi phục lỗi hệ điều hành",
    "enable": "✅ Vừa bật tự khởi động",
    "disable": "⛔ Vừa tắt tự khởi động",
    "disk": "💾 Vừa kiểm tra dung lượng ổ đĩa",
    "ports": "🌐 Vừa quét cổng mạng đang mở",
    "errors": "📜 Vừa đọc 15 log lỗi hệ thống",
    "top": "⚡ Vừa kiểm tra top tiến trình CPU/RAM",
    "info": "🖥️ Vừa kiểm tra thông tin Kernel & OS"
  }};
  const label = map[action] || ("⚡ Hành động: " + action);
  return service ? `${{label}} — ${{service}}` : label;
}}

async function pollServer() {{
  try {{
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 2500);
    const resp = await fetch(targetUrl + "/api/metrics", {{ signal: ctrl.signal, cache: "no-store" }});
    clearTimeout(timer);
    if (!resp.ok) throw new Error("HTTP " + resp.status);
    const d = await resp.json();

    const osState = d.systemd_state || "unknown";
    const failedTxt = (d.failed_units || "").trim();
    const isDegraded = (osState !== "running" || failedTxt.length > 0);
    const mode = isDegraded ? "degraded" : "running";

    document.body.dataset.mode = mode;
    document.getElementById("st_os").textContent = osState.toUpperCase();
    document.getElementById("st_uptime").textContent = d.uptime || "--";
    if (d.loadavg) {{
      document.getElementById("st_load").textContent =
        `${{d.loadavg["1m"].toFixed(2)}} / ${{d.loadavg["5m"].toFixed(2)}} / ${{d.loadavg["15m"].toFixed(2)}}`;
    }}
    document.getElementById("st_mem").textContent = d.memory_table || "--";
    document.getElementById("st_sync").textContent = nowTime();

    if (mode === "running") {{
      document.getElementById("hero_title").textContent = "SERVER HOẠT ĐỘNG BÌNH THƯỜNG";
      document.getElementById("hero_sub").textContent =
        `Kết nối ổn định tới ${{targetUrl}} — Không phát hiện dịch vụ nào gặp sự cố.`;
      document.getElementById("failed_tag").textContent = "ALL NORMAL";
      document.getElementById("st_failed").textContent = "✅ Không có service nào bị lỗi. Hệ thống đang chạy ổn định.";
    }} else {{
      const isDemoCrash = failedTxt.includes("demo-crash");
      document.getElementById("hero_title").textContent = isDemoCrash
        ? "CẢNH BÁO: DEMO LỖI ĐANG KÍCH HOẠT!"
        : "CẢNH BÁO: HỆ THỐNG ĐANG DEGRADED!";
      document.getElementById("hero_sub").textContent = isDemoCrash
        ? "Phát hiện demo-crash.service vừa gặp sự cố trên server chính! Hãy chạy Diagnose hoặc Khôi phục OS để xem client tự đổi trạng thái."
        : "Server chính đang có dịch vụ bị lỗi. Kiểm tra danh sách bên dưới.";
      document.getElementById("failed_tag").textContent = isDemoCrash ? "DEMO-CRASH ACTIVE" : "DEGRADED";
      document.getElementById("st_failed").textContent = failedTxt || "Trạng thái hệ thống: " + osState;
    }}

    const evAction = d.last_action || "idle";
    const evSvc = d.last_service || "";
    const evTime = d.last_event_time || "";
    const evText = describeAction(evAction, evSvc);
    document.getElementById("demo_text").textContent = evTime ? `[${{evTime}}] ${{evText}}` : evText;

    const eventKey = `${{evTime}}|${{evAction}}|${{evSvc}}`;
    if (prevEventKey !== null && eventKey !== prevEventKey && evAction !== "idle") {{
      addEvent(`Demo/Thao tác trên server: ${{evText}}`, evAction === "diagnose" ? "ev-warn" : "ev-ok");
    }}
    prevEventKey = eventKey;

    if (prevMode !== mode || prevFailed !== failedTxt) {{
      if (mode === "running") {{
        addEvent("Server chính chuyển sang trạng thái RUNNING (bình thường).", "ev-ok");
      }} else {{
        const msg = failedTxt.includes("demo-crash")
          ? "🚨 Phát hiện lỗi demo-crash.service — Giao diện client đã chuyển sang chế độ CẢNH BÁO!"
          : `🚨 Server chuyển sang trạng thái ${{osState.toUpperCase()}}!`;
        addEvent(msg, "ev-err");
      }}
      prevMode = mode;
      prevFailed = failedTxt;
    }}
  }} catch (err) {{
    document.body.dataset.mode = "offline";
    document.getElementById("hero_title").textContent = "MẤT KẾT NỐI TỚI SERVER CHÍNH";
    document.getElementById("hero_sub").textContent =
      `Không thể kết nối tới ${{targetUrl}}. Đang tự động thử kết nối lại mỗi 1.5 giây...`;
    document.getElementById("st_os").textContent = "OFFLINE";
    document.getElementById("failed_tag").textContent = "DISCONNECTED";
    document.getElementById("st_failed").textContent = "⏳ Server chính đang tạm dừng hoặc không truy cập được qua LAN.";
    document.getElementById("demo_text").textContent = "Đang chờ server chính trực tuyến trở lại...";
    if (prevMode !== "offline") {{
      addEvent("⚠ Mất kết nối tới server chính (" + targetUrl + "). Đang chờ kết nối lại...", "ev-warn");
      prevMode = "offline";
    }}
  }}
}}

pollServer();
setInterval(pollServer, 1500);
</script>
</body>
</html>
"""


def main():
    lan_ip = detect_lan_ip()
    parser = argparse.ArgumentParser(description="LAN Demo Client for MCP Linux Service Manager")
    parser.add_argument("--server", default=f"http://{lan_ip}:8080", help="Main server URL (default: http://<lan-ip>:8080)")
    parser.add_argument("--host", default="0.0.0.0", help="Client bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8081, help="Client web UI port (default: 8081)")
    args = parser.parse_args()

    html_bytes = build_html(args.server).encode("utf-8")

    class ClientHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                payload = json.dumps({
                    "status": "UP",
                    "role": "lan-demo-client",
                    "target_server": args.server,
                    "port": args.port,
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=UTF-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def log_message(self, format, *args_log):
            pass

    class ReusableTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    print("==============================================", flush=True)
    print(" MCP LAN Demo Client Viewer", flush=True)
    print(f" Client Local : http://127.0.0.1:{args.port}", flush=True)
    print(f" Client LAN   : http://{lan_ip}:{args.port}", flush=True)
    print(f" Target Server: {args.server}", flush=True)
    print("==============================================", flush=True)

    with ReusableTCPServer((args.host, args.port), ClientHandler) as httpd:
        httpd.serve_forever()


if __name__ == "__main__":
    main()
