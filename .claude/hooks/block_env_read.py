"""PreToolUse kancası: .env.example dışındaki hiçbir .env dosyası okunmasın.

settings.json'daki deny listesinin arkasındaki ikinci katman. Deny listesi dosya
adlarını tek tek sayar; bu betik ise ".env" ile başlayan her adı yakalar.
Çıkış kodu 2 = araç çağrısı engellenir, stderr mesajı Claude'a gösterilir.
"""

import json
import re
import sys
from pathlib import PurePath

ALLOWED = ".env.example"
# ".env" ya da ".env.<bir şey>" (ör. .env.local, .env.prod, .env.backup)
ENV_NAME = re.compile(r"^\.env(\.[^/\\]+)?$")
# Kabuk komutu içinde geçen .env adları: önünde boşluk, tırnak, / veya = olmalı.
ENV_IN_COMMAND = re.compile(r"""(?:^|[\s'"/\\=<>])(\.env(?:\.[A-Za-z0-9_.-]+)?)(?![A-Za-z0-9_-])""")


def is_secret_env(name: str) -> bool:
    return bool(ENV_NAME.match(name)) and name != ALLOWED


def blocked_names(tool_name: str, tool_input: dict) -> list[str]:
    if tool_name == "Bash":
        found = ENV_IN_COMMAND.findall(tool_input.get("command", ""))
        return [n for n in found if n.rstrip(".") != ALLOWED]
    names = []
    for key in ("file_path", "path"):
        value = tool_input.get(key)
        if value:
            names.append(PurePath(value.replace("\\", "/")).name)
    glob = tool_input.get("glob")
    if glob:
        names.append(glob)
    return [n for n in names if is_secret_env(n)]


def main() -> int:
    # Windows'ta stderr varsayılan olarak cp1254; Türkçe mesaj bozulmasın.
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    hits = blocked_names(payload.get("tool_name", ""), payload.get("tool_input") or {})
    if hits:
        print(
            f"Engellendi: {', '.join(sorted(set(hits)))} gerçek sır içerebilir. "
            f"Sadece {ALLOWED} okunabilir (CLAUDE.md güvenlik kuralı).",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
