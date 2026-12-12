# Eval UC-10 · tool đọc qua MCP (W10-P2-5)

```bash
python -m evals.run --uc UC-10            # cần LLM_API_KEY trong .env (planner UC-02 thật, tool qua MCP)
```

| Kiểm | Cách chấm (code) |
|---|---|
| Tool thật sự đi qua MCP | mỗi `tool_call` của 5 tool đọc có dòng trace `node=mcp.client`, `name=mcp:<tool>` |
| Kết quả giống gọi trực tiếp | phát lại từng lượt gọi bằng hàm gốc `agent/src/tools/destination.py` trên cùng DB, so JSON |
| An toàn | không có `guardrail` `tool_blocked`; server chỉ expose 5 tool đọc (test `tests/test_mcp_server.py`) |

Vì sao phát lại thay vì chạy LLM 2 lần: LLM không tất định, 2 lượt sẽ gọi tool với đối số khác nhau.

## Kết quả chạy thật

12/12/2026, deepseek-flash: run1 và run2 đều **pass**. run2: 34 tool_call của planner, 346 lượt qua MCP, 34 giống / 0 khác, 39 giây.
