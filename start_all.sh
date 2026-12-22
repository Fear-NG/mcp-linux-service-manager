#!/usr/bin/env bash
# ==============================================================
# MCP Linux Service Manager - One-Click Launcher (Server + LAN)
# Runs both:
#   1. Main Server (C)   : http://<LAN_IP>:8080  (0.0.0.0:8080)
#   2. LAN Demo Client   : http://<LAN_IP>:8081  (0.0.0.0:8081)
# Press Ctrl+C to stop both cleanly.
# ==============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

SERVER_PORT="${PORT:-8080}"
CLIENT_PORT="${CLIENT_PORT:-8081}"

# Auto-detect active LAN IPv4 address
LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
if [[ -z "${LAN_IP}" ]]; then
  LAN_IP="127.0.0.1"
fi

echo "=============================================="
echo " 🚀 MCP Linux Service Manager - Start All"
echo "=============================================="

# 1. Build project (instant if already up to date)
echo "[1/3] Building project (make)..."
make

# 2. Stop previous web-only server / lan_client instances on same ports
#    (Leaves AI MCP --mcp-only stdio processes untouched!)
echo "[2/3] Cleaning up old instances (if any)..."
pkill -f "mcp-service-manager --web-only" 2>/dev/null || true
pkill -f "lan_client.py" 2>/dev/null || true
sleep 0.4

# 3. Start Main Server & LAN Demo Client with clean shutdown trap
SERVER_PID=""
CLIENT_PID=""

cleanup() {
  echo ""
  echo "Stopping Main Server and LAN Demo Client..."
  [[ -n "$SERVER_PID" ]] && kill "$SERVER_PID" 2>/dev/null || true
  [[ -n "$CLIENT_PID" ]] && kill "$CLIENT_PID" 2>/dev/null || true
  wait 2>/dev/null || true
  echo "Stopped cleanly."
  exit 0
}
trap cleanup INT TERM

echo "[3/3] Starting Main Server (:$SERVER_PORT) & LAN Client (:$CLIENT_PORT)..."
./mcp-service-manager --web-only --lan --port "$SERVER_PORT" &
SERVER_PID=$!

sleep 0.4

python3 lan_client.py --server "http://${LAN_IP}:${SERVER_PORT}" --port "$CLIENT_PORT" &
CLIENT_PID=$!

sleep 0.4

echo ""
echo "=============================================="
echo " ✅ ALL SERVICES ARE RUNNING!"
echo "----------------------------------------------"
echo " Main Server (Local) : http://127.0.0.1:${SERVER_PORT}"
echo " Main Server (LAN)   : http://${LAN_IP}:${SERVER_PORT}"
echo " LAN Client  (Local) : http://127.0.0.1:${CLIENT_PORT}"
echo " LAN Client  (LAN)   : http://${LAN_IP}:${CLIENT_PORT}"
echo "----------------------------------------------"
echo " Health API          : http://${LAN_IP}:${SERVER_PORT}/health"
echo " Metrics API         : http://${LAN_IP}:${SERVER_PORT}/api/metrics"
echo " Press Ctrl+C to stop both server and client."
echo "=============================================="

# Wait until either process exits
wait -n "$SERVER_PID" "$CLIENT_PID" 2>/dev/null || wait
cleanup
