"""UC-10 · MCP server (stdio) bọc 5 tool ĐỌC dữ liệu điểm đến (W10-P2-4).

    python -m agent.src.mcp.server            # chạy stdio, dùng DB_PATH như backend
    npx @modelcontextprotocol/inspector python -m agent.src.mcp.server   # xem bằng MCP Inspector

- Gọi thẳng hàm trong agent/src/tools/destination.py: không viết lại logic, cùng validate input, cùng lỗi.
- Chỉ tool đọc. Không expose get_weather_forecast (ghi weather_snapshots) hay bất kỳ thao tác ghi DB nào.
- Mô tả tool = docstring gốc, để host pin SHA-256 mô tả (docs/security.md mục 7).
"""

import functools
import inspect
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from agent.src.tools import destination

SERVER_NAME = "hue-destination"
READ_TOOLS = (
    destination.search_poi,
    destination.get_poi,
    destination.get_opening_hours,
    destination.get_travel_time,
    destination.check_restricted_area,
)
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def _structured(fn):
    """Cùng hàm gốc, chỉ ghi rõ kiểu trả về (dict → dict[str, Any]) để FastMCP trả structuredContent."""

    @functools.wraps(fn)
    def tool(*args, **kwargs):
        return fn(*args, **kwargs)

    ret = inspect.signature(fn).return_annotation
    tool.__annotations__ = dict(fn.__annotations__) | {
        "return": list[dict[str, Any]] if getattr(ret, "__origin__", ret) is list else dict[str, Any]
    }
    tool.__signature__ = inspect.signature(fn).replace(return_annotation=tool.__annotations__["return"])
    return tool


def build_server() -> FastMCP:
    server = FastMCP(
        SERVER_NAME,
        instructions="Tra cứu dữ liệu POI Huế có nguồn (chỉ đọc). Giá/giờ null = chưa xác minh, không phải miễn phí.",
        log_level="WARNING",  # stdout là kênh JSON-RPC; log INFO mỗi request chỉ gây nhiễu stderr
    )
    for fn in READ_TOOLS:
        # structured_output=True: kết quả dict/list trả nguyên cấu trúc (structuredContent) để client so khớp được
        server.tool(name=fn.__name__, description=fn.__doc__, annotations=READ_ONLY, structured_output=True)(
            _structured(fn)
        )
    return server


mcp = build_server()

if __name__ == "__main__":
    mcp.run("stdio")
