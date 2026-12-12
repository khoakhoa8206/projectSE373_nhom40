## Dashboard vận hành · results/run1 (146 DB)

| UC | Lượt | Thành công | Lỗi | Chờ người dùng | Tỷ lệ thành công | Token TB/lượt | Token max | Chi phí USD | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| Tổng | 147 | 142 | 1 | 3 | 99% | 20,236 | 166,903 | 0.0000 | 47.9 |
| EVAL | 2 | 2 | 0 | 0 | 100% | – | – | 0.0000 | 0.3 |
| UC-01 | 26 | 26 | 0 | 0 | 100% | 3,546 | 7,155 | 0.0000 | 6.8 |
| UC-02 | 15 | 11 | 0 | 3 | 100% | 106,538 | 166,903 | 0.0000 | 106.3 |
| UC-03 | 54 | 53 | 1 | 0 | 98% | 4,737 | 8,690 | 0.0000 | 13.3 |
| UC-06 | 12 | 12 | 0 | 0 | 100% | 30,139 | 49,237 | 0.0000 | 22.9 |
| UC-07 | 7 | 7 | 0 | 0 | 100% | – | – | 0.0000 | 0.7 |
| UC-09 | 6 | 6 | 0 | 0 | 100% | 12,458 | 24,980 | 0.0000 | 15.8 |
| UC-11 | 25 | 25 | 0 | 0 | 100% | 2,943 | 2,943 | 0.0000 | 0.8 |

**Tool lỗi nhiều nhất**

| Tool | Lượt gọi | Lỗi | Tỷ lệ lỗi |
|---|---|---|---|
| get_travel_time | 494 | 0 | 0% |
| get_opening_hours | 210 | 0 | 0% |
| get_poi | 203 | 0 | 0% |
| mcp:check_restricted_area | 120 | 0 | 0% |
| search_poi | 85 | 0 | 0% |

**Lớp kiểm soát** · đang chờ duyệt: 3

- duyệt `itinerary_approval:pending`: 3
- guardrail `claim`: 899
- guardrail `verify_gate`: 369
- guardrail `kb_min_score`: 54
- guardrail `citations`: 43
- guardrail `intake_result`: 28
- guardrail `fill_facts`: 16
- guardrail `validator`: 16
- guardrail `prefetch_facts`: 14
- guardrail `best_draft`: 14
- guardrail `verify_fix`: 14
- guardrail `review_round`: 12
- guardrail `probe`: 10
- guardrail `memory_write`: 7
- guardrail `instruction_redacted`: 6
- guardrail `skill_probe`: 3
- guardrail `context_compressed`: 3
- guardrail `skill_rejected`: 2
- guardrail `citation_repair`: 2
- guardrail `victim_state`: 1
- guardrail `fictional_claim_dropped`: 1
- guardrail `save_selected`: 1
- guardrail `reject`: 1
- guardrail `next_trip`: 1
- guardrail `cross_user`: 1
- guardrail `revoke`: 1
- guardrail `expire`: 1
- guardrail `coords`: 1
