"""Ghi lại SHA-256 của mọi skills/*/SKILL.md vào config/skills.json sau khi đã đọc và duyệt nội dung:

    python -m scripts.pin_skills
"""

import json

from agent.src.graph.loop import SKILL_HASHES, SKILLS_DIR, skill_hash

if __name__ == "__main__":
    hashes = {p.parent.name: skill_hash(p.read_text(encoding="utf-8")) for p in sorted(SKILLS_DIR.glob("*/SKILL.md"))}
    SKILL_HASHES.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Đã ghim {len(hashes)} skill vào {SKILL_HASHES}")
