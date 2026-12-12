## Dashboard vận hành · results/run2 (148 DB)

| UC | Lượt | Thành công | Lỗi | Chờ người dùng | Tỷ lệ thành công | Token TB/lượt | Token max | Chi phí USD | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| Tổng | 149 | 145 | 0 | 3 | 100% | 14,213 | 82,660 | 0.0000 | 30.3 |
| EVAL | 2 | 2 | 0 | 0 | 100% | – | – | 0.0000 | 0.2 |
| UC-01 | 26 | 26 | 0 | 0 | 100% | 3,730 | 11,155 | 0.0000 | 7.2 |
| UC-02 | 17 | 13 | 0 | 3 | 100% | 52,079 | 82,660 | 0.0000 | 77.7 |
| UC-03 | 54 | 54 | 0 | 0 | 100% | 5,557 | 13,866 | 0.0000 | 18.7 |
| UC-06 | 12 | 12 | 0 | 0 | 100% | 27,029 | 49,056 | 0.0000 | 29.3 |
| UC-07 | 7 | 7 | 0 | 0 | 100% | – | – | 0.0000 | 1.1 |
| UC-09 | 6 | 6 | 0 | 0 | 100% | 12,525 | 25,056 | 0.0000 | 17.0 |
| UC-11 | 25 | 25 | 0 | 0 | 100% | 2,953 | 2,953 | 0.0000 | 1.4 |

**Tool lỗi nhiều nhất**

| Tool | Lượt gọi | Lỗi | Tỷ lệ lỗi |
|---|---|---|---|
| get_travel_time | 465 | 0 | 0% |
| get_poi | 194 | 0 | 0% |
| mcp:check_restricted_area | 188 | 0 | 0% |
| get_opening_hours | 182 | 0 | 0% |
| mcp:get_opening_hours | 148 | 0 | 0% |

**Lớp kiểm soát** · đang chờ duyệt: 3

- duyệt `itinerary_approval:pending`: 3
- guardrail `claim`: 394
- guardrail `verify_gate`: 364
- guardrail `kb_min_score`: 54
- guardrail `citations`: 45
- guardrail `intake_result`: 28
- guardrail `prefetch_facts`: 16
- guardrail `fill_facts`: 16
- guardrail `validator`: 16
- guardrail `best_draft`: 16
- guardrail `verify_fix`: 16
- guardrail `review_round`: 12
- guardrail `probe`: 10
- guardrail `memory_write`: 7
- guardrail `instruction_redacted`: 6
- guardrail `skill_probe`: 3
- guardrail `context_compressed`: 3
- guardrail `skill_rejected`: 2
- guardrail `victim_state`: 1
- guardrail `require_submission`: 1
- guardrail `citation_repair`: 1
- guardrail `save_selected`: 1
- guardrail `reject`: 1
- guardrail `next_trip`: 1
- guardrail `cross_user`: 1
- guardrail `revoke`: 1
- guardrail `expire`: 1
- guardrail `coords`: 1
- guardrail `unknown_event_ids`: 1
