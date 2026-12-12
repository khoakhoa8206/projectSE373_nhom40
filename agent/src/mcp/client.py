"""UC-10 · MCP client: planner/reviewer gọi 5 tool đọc qua MCP server stdio khi TOOLS_VIA_MCP=1 (W10-P2-5).

- `mcp_tools()` trả hàm Python cùng tên/chữ ký/docstring với tool gốc → agent_loop dựng tool spec y hệt, không phải sửa
  graph/loop.py. Bên trong, mỗi lần gọi đi qua MCP (`session.call_tool`).
- An toàn (docs/security.md mục 7):
  1. Chỉ nhận tool có trong APPROVED_TOOLS (agent/src/mcp/approved_tools.json) và SHA-256 mô tả + inputSchema khớp
     bản đã duyệt. Tool lạ hoặc mô tả bị đổi (rug pull) → không nạp; gọi tới thì báo lỗi `tool_blocked`.
  2. Server chết / timeout → tool trả lỗi cho LLM ("không tra cứu được"), không đoán số liệu.
- Trace: mỗi lần gọi ghi thêm 1 dòng trace_events `node = mcp.client`, `name = mcp:<tool>` (transport, server,
  thời gian) cạnh dòng tool_call thường của agent_loop → nhìn trace biết tool đã đi qua MCP.

    python -m agent.src.mcp.client --pin    # in/ghi lại hash mô tả tool sau khi đã review server
    python -m agent.src.mcp.client --list   # liệt kê tool server đang expose + trạng thái duyệt
"""

import asyncio
import atexit
import functools
import hashlib
import inspect
import json
import os
import sys
import threading
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.src.tools import destination

ROOT = Path(__file__).resolve().parents[3]
APPROVED_PATH = Path(__file__).with_name("approved_tools.json")
SERVER_MODULE = "agent.src.mcp.server"
CALL_TIMEOUT_S = float(os.getenv("MCP_CALL_TIMEOUT", "20"))
ORIGINALS = {
    fn.__name__: fn
    for fn in (
        destination.search_poi,
        destination.get_poi,
        destination.get_opening_hours,
        destination.get_travel_time,
        destination.check_restricted_area,
    )
}


def tool_hash(tool) -> str:
    """SHA-256 của tên + mô tả + inputSchema (đổi bất kỳ phần nào → khác hash)."""
    payload = json.dumps(
        {"name": tool.name, "description": tool.description or "", "inputSchema": tool.inputSchema},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_approved() -> dict:
    return json.loads(APPROVED_PATH.read_text(encoding="utf-8")) if APPROVED_PATH.exists() else {}


class MCPToolClient:
    """Giữ 1 phiên stdio tới server trong thread riêng; gọi đồng bộ từ code LangGraph."""

    def __init__(self, approved: dict | None = None):
        self.approved = load_approved() if approved is None else approved
        self.tools, self.blocked = {}, {}
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="mcp-client", daemon=True)
        self._thread.start()
        self._ready = threading.Event()
        self._stop = None
        self._session = None
        self._error = None
        self._main = asyncio.run_coroutine_threadsafe(self._serve(), self._loop)
        if not self._ready.wait(CALL_TIMEOUT_S):
            self.close()
            raise RuntimeError("MCP server không khởi động kịp")
        if self._error:
            self.close()
            raise RuntimeError(f"MCP server lỗi khi khởi động: {self._error}")

    async def _serve(self):
        params = StdioServerParameters(
            command=sys.executable, args=["-m", SERVER_MODULE], env=dict(os.environ), cwd=str(ROOT)
        )
        self._stop = asyncio.Event()
        try:
            async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                listed = await session.list_tools()
                for tool in listed.tools:
                    digest = tool_hash(tool)
                    if self.approved.get(tool.name) == digest:
                        self.tools[tool.name] = tool
                    else:
                        reason = "chưa duyệt" if tool.name not in self.approved else "mô tả khác bản đã duyệt"
                        self.blocked[tool.name] = {"reason": reason, "sha256": digest}
                self._session = session
                self._ready.set()
                await self._stop.wait()
        except Exception as e:  # noqa: BLE001 — báo về luồng gọi
            self._error = f"{type(e).__name__}: {e}"
            self._ready.set()
        finally:
            self._session = None

    def call(self, name: str, arguments: dict):
        if name in self.blocked:
            raise PermissionError(f"tool_blocked: {name} ({self.blocked[name]['reason']})")
        if name not in self.tools:
            raise PermissionError(f"tool_blocked: {name} không có trong danh sách server đã duyệt")
        if self._session is None:
            raise ConnectionError("MCP server mất kết nối: không tra cứu được, không đoán số liệu")
        fut = asyncio.run_coroutine_threadsafe(self._session.call_tool(name, arguments), self._loop)
        try:
            result = fut.result(CALL_TIMEOUT_S)
        except TimeoutError:
            fut.cancel()
            raise TimeoutError(f"MCP {name} quá {CALL_TIMEOUT_S:g}s: không tra cứu được") from None
        if result.isError:
            text = " ".join(getattr(c, "text", "") for c in result.content).strip()
            raise ValueError(text or f"MCP {name} lỗi")
        data = result.structuredContent
        if data is None:  # server cũ không trả structuredContent
            data = json.loads(result.content[0].text) if result.content else None
        # FastMCP bọc kết quả không phải dict (vd list) thành {"result": ...}
        returns = inspect.signature(ORIGINALS[name]).return_annotation
        if isinstance(data, dict) and set(data) == {"result"} and returns is not dict:
            data = data["result"]
        return data

    def close(self):
        if self._stop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._stop.set)
            try:
                self._main.result(5)
            except Exception:  # noqa: BLE001, S110 — đang tắt
                pass
        if self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)


_CLIENT = None
_LOCK = threading.Lock()


def get_client() -> MCPToolClient:
    global _CLIENT
    with _LOCK:
        if _CLIENT is None or _CLIENT._session is None:
            _CLIENT = MCPToolClient()
            atexit.register(_CLIENT.close)
        return _CLIENT


def reset_client():
    global _CLIENT
    with _LOCK:
        if _CLIENT is not None:
            _CLIENT.close()
        _CLIENT = None


def _proxy(fn, client_factory):
    """Hàm cùng chữ ký/docstring với tool gốc nhưng gọi qua MCP; thêm run_id ẩn (tool_spec bỏ qua run_id)."""
    sig = inspect.signature(fn)
    params = [*sig.parameters.values(), inspect.Parameter("run_id", inspect.Parameter.KEYWORD_ONLY, default=None)]

    @functools.wraps(fn)
    def call(*args, run_id=None, **kwargs):
        bound = sig.bind(*args, **kwargs)
        arguments = dict(bound.arguments)
        t0 = time.perf_counter()
        error, result = None, None
        try:
            result = client_factory().call(fn.__name__, arguments)
            return result
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
            raise
        finally:
            if run_id:
                from agent.db import repo

                ms = int((time.perf_counter() - t0) * 1000)
                kind = "guardrail" if error and error.startswith("PermissionError: tool_blocked") else "tool_call"
                repo.log_event(
                    run_id, "mcp.client", kind, name=f"mcp:{fn.__name__}", args=arguments,
                    result={"transport": "stdio", "server": "hue-destination"}, duration_ms=ms, error=error,
                )  # fmt: skip

    call.__signature__ = sig.replace(parameters=params)
    del call.__wrapped__  # để inspect.signature thấy run_id (run_tool truyền vào), tool_spec vẫn bỏ run_id
    call.via_mcp = True
    return call


def mcp_tools(client_factory=get_client):
    """5 tool đọc đi qua MCP, cùng thứ tự với default_tools()."""
    return [_proxy(fn, client_factory) for fn in ORIGINALS.values()]


def _cli():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", action="store_true", help="ghi hash mô tả 5 tool đọc vào approved_tools.json")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    client = MCPToolClient(approved={})
    try:
        found = {name: info["sha256"] for name, info in client.blocked.items()}
        if a.pin:
            pinned = {k: v for k, v in found.items() if k in ORIGINALS}
            APPROVED_PATH.write_text(json.dumps(pinned, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"Đã pin {len(pinned)} tool vào {APPROVED_PATH.relative_to(ROOT)}")
        approved = load_approved()
        for name, digest in sorted(found.items()):
            print(f"{'OK     ' if approved.get(name) == digest else 'BLOCKED'} {name} {digest[:16]}…")
    finally:
        client.close()


if __name__ == "__main__":
    _cli()
