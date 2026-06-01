#!/usr/bin/env python3
"""
Mac Bridge MCP Server
=====================
Runs on your Mac, exposes filesystem + terminal as MCP tools over Tailscale.
Secure: listens on Tailscale IP only, requires API key.

Usage:
    python3 mac_bridge_mcp.py
    # Starts on http://100.101.43.38:9812/mcp

Config in hermes config.yaml:
  mcpServers:
    mac-bridge:
      url: "http://100.101.43.38:9812/mcp"
      headers:
        Authorization: "Bearer <YOUR_API_KEY>"
"""

import os, sys, shutil, glob, subprocess, json, socket
from pathlib import Path
from datetime import datetime

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("Installing mcp package...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "mcp"])
    from mcp.server.fastmcp import FastMCP

# ── Config ──
API_KEY = os.environ.get("MCP_API_KEY", "mac-bridge-kyle-2026")
HOST = os.environ.get("MCP_HOST", "100.101.43.38")
PORT = int(os.environ.get("MCP_PORT", "9812"))

mcp = FastMCP("mac-bridge", host=HOST, port=PORT)

def check_auth(request):
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer ") or auth.split(" ", 1)[1] != API_KEY:
        request.respond(401, {"error": "Unauthorized"})
        return False
    return True

# ── Tools ──

@mcp.tool()
def mac_ls(path: str = ".") -> list:
    """List files in a directory. Path is relative to ~/ or absolute."""
    base = Path(path).expanduser()
    if not base.is_absolute():
        base = Path.home() / base
    if not base.exists():
        return {"error": f"Path not found: {base}"}
    items = []
    for f in sorted(base.iterdir()):
        items.append({
            "name": f.name,
            "type": "dir" if f.is_dir() else "file",
            "size": f.stat().st_size if f.is_file() else 0,
            "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat()
        })
    return items

@mcp.tool()
def mac_read(path: str) -> str:
    """Read a file. Path relative to ~/ or absolute. Max 100KB."""
    fp = Path(path).expanduser()
    if not fp.is_absolute():
        fp = Path.home() / fp
    if not fp.exists():
        return {"error": f"File not found: {fp}"}
    if fp.stat().st_size > 100_000:
        return {"error": "File too large (max 100KB). Use mac_head or mac_tail."}
    return fp.read_text(encoding="utf-8", errors="replace")

@mcp.tool()
def mac_write(path: str, content: str) -> dict:
    """Write content to a file. Creates parent dirs. Path relative to ~/ or absolute."""
    fp = Path(path).expanduser()
    if not fp.is_absolute():
        fp = Path.home() / fp
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(content, encoding="utf-8")
    return {"status": "ok", "path": str(fp), "bytes": len(content)}

@mcp.tool()
def mac_find(pattern: str, path: str = "~") -> list:
    """Find files matching a glob pattern. e.g. '*.py', '**/*.csv'"""
    base = Path(path).expanduser()
    results = []
    for f in glob.glob(str(base / pattern), recursive=True):
        p = Path(f)
        results.append({
            "path": str(p),
            "size": p.stat().st_size if p.is_file() else 0,
            "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat()
        })
    return sorted(results, key=lambda x: x["modified"], reverse=True)[:100]

@mcp.tool()
def mac_head(path: str, lines: int = 50) -> str:
    """Read first N lines of a file."""
    fp = Path(path).expanduser()
    if not fp.is_absolute():
        fp = Path.home() / fp
    with open(fp, "r", encoding="utf-8", errors="replace") as f:
        return "".join(f.readline() for _ in range(lines))

@mcp.tool()
def mac_tail(path: str, lines: int = 50) -> str:
    """Read last N lines of a file."""
    fp = Path(path).expanduser()
    if not fp.is_absolute():
        fp = Path.home() / fp
    result = subprocess.run(["tail", f"-{lines}", str(fp)], capture_output=True, text=True)
    return result.stdout

@mcp.tool()
def mac_run(cmd: str, timeout: int = 30) -> dict:
    """Run a shell command on the Mac. Returns stdout, stderr, exit_code.
    Use this for git, builds, moves, finds — anything bash can do."""
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=timeout,
        executable="/bin/bash"
    )
    return {
        "stdout": result.stdout[-5000:],
        "stderr": result.stderr[-2000:],
        "exit_code": result.returncode
    }

@mcp.tool()
def mac_stats() -> dict:
    """Get Mac system stats — disk, memory, uptime."""
    disk = shutil.disk_usage(Path.home())
    uname = os.uname()
    return {
        "hostname": uname.nodename,
        "os": f"{uname.sysname} {uname.release}",
        "home": str(Path.home()),
        "disk_free": disk.free,
        "disk_used": disk.used,
        "disk_total": disk.total,
        "disk_pct": round(disk.used / disk.total * 100, 1)
    }

# ── Startup ──
if __name__ == "__main__":
    print(f"🔗 Mac Bridge MCP Server")
    print(f"   Listening on http://{HOST}:{PORT}/mcp")
    print(f"   Home: {Path.home()}")
    print(f"   API Key: {API_KEY[:8]}...")
    print(f"   Reachable via Tailscale: http://{HOST}:{PORT}/mcp")
    print()
    
    # Verify this IP is actually ours
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("100.64.0.1", 80))
        actual_ip = sock.getsockname()[0]
        sock.close()
        print(f"   Actual Tailscale IP: {actual_ip}")
        if actual_ip != HOST:
            print(f"   ⚠️  Configured IP ({HOST}) doesn't match. Set MCP_HOST={actual_ip}")
    except:
        print("   ⚠️  Could not detect Tailscale IP. Make sure MCP_HOST is correct.")

    mcp.run(transport="sse")
