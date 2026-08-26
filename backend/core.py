from typing import Optional, List
from datetime import date
import json, os, uuid, re
from pathlib import Path

# ── Markdown Knowledge Base Loader ────────────────────────────────────────────

KB_DIR = Path(__file__).parent / "knowledge_base"


def _parse_brand_md(filepath: Path) -> Optional[dict]:
    """
    Parse a brand Markdown file into a brand dict.

    Expected format:
      ---
      id: brand_id
      name: Brand Name
      description: One-line description.
      ---

      ## Policy Title
      id: policy_id
      type: return|refund|shipping|cancellation

      Policy content text...
    """
    text = filepath.read_text(encoding="utf-8").lstrip("\ufeff")  # strip Windows BOM

    # ── 1. Parse YAML frontmatter ────────────────────────────────────────────
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not fm_match:
        print(f"[KB Loader] WARNING: No frontmatter found in {filepath.name}, skipping.")
        return None

    brand_meta: dict = {}
    for line in fm_match.group(1).splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            brand_meta[key.strip()] = val.strip()

    required_fields = ("id", "name", "description")
    if not all(f in brand_meta for f in required_fields):
        print(f"[KB Loader] WARNING: Missing fields in {filepath.name}, skipping.")
        return None

    # ── 2. Parse policy sections (## headings) ───────────────────────────────
    body = text[fm_match.end():]
    raw_sections = re.split(r"^## ", body, flags=re.MULTILINE)

    policies: List[dict] = []
    for section in raw_sections:
        section = section.strip()
        if not section:
            continue

        lines = section.splitlines()
        title = lines[0].strip()  # first line is the heading text
        meta: dict = {}
        content_lines: List[str] = []
        in_meta = True

        for line in lines[1:]:
            stripped = line.strip()
            if in_meta and ":" in stripped and not stripped.startswith("#"):
                key, _, val = stripped.partition(":")
                k = key.strip()
                if k in ("id", "type"):
                    meta[k] = val.strip()
                    continue
            in_meta = False
            content_lines.append(line)

        content = "\n".join(content_lines).strip()

        if "id" not in meta or "type" not in meta or not content:
            print(f"[KB Loader] WARNING: Skipping incomplete section '{title}' in {filepath.name}")
            continue

        policies.append({
            "id":      meta["id"],
            "type":    meta["type"],
            "title":   title,
            "content": content,
        })

    if not policies:
        print(f"[KB Loader] WARNING: No valid policies found in {filepath.name}")
        return None

    return {
        "id":          brand_meta["id"],
        "name":        brand_meta["name"],
        "description": brand_meta["description"],
        "policies":    policies,
    }


def _load_brands_from_kb() -> List[dict]:
    """Scan backend/knowledge_base/ and load all brand *.md files."""
    if not KB_DIR.exists():
        print(f"[KB Loader] WARNING: knowledge_base directory not found at {KB_DIR}")
        return []
    brands = []
    for md_file in sorted(KB_DIR.glob("*.md")):
        if md_file.name.lower() == "readme.md":
            continue
        brand = _parse_brand_md(md_file)
        if brand:
            brands.append(brand)
            print(f"[KB Loader] Loaded brand '{brand['name']}' ({len(brand['policies'])} policies) from {md_file.name}")
    print(f"[KB Loader] Total brands loaded: {len(brands)}")
    return brands


# Load brands dynamically from Markdown files at import time
BRANDS: List[dict] = _load_brands_from_kb()


KEYWORD_MAP = {
    "return":       ["return", "exchange", "send back", "policy"],
    "refund":       ["refund", "money", "broken", "damaged", "dent", "faulty",
                     "replacement", "replace", "shattered", "cracked", "leak",
                     "torn", "stale", "photo"],
    "shipping":     ["ship", "delivery", "arrive", "days", "tracking", "charge",
                     "postage", "courier", "express"],
    "cancellation": ["cancel", "stop", "modify", "change order"],
}


def get_brand(brand_id: str) -> Optional[dict]:
    return next((b for b in BRANDS if b["id"] == brand_id), None)


def search_policies(brand_id: str, query: str) -> List[dict]:
    """Keyword-based fallback policy search (used only if Qdrant is unavailable)."""
    brand = get_brand(brand_id)
    if not brand:
        return []
    q = query.lower()
    matches = [
        p for p in brand["policies"]
        if any(kw in q for kw in KEYWORD_MAP.get(p["type"], []))
    ]
    if not matches:
        matches = [p for p in brand["policies"] if p["type"] in ("return", "refund")]
    return matches


# ── Flat-file JSON Database ───────────────────────────────────────────────────

DB_PATH = Path(__file__).parent.parent / "src" / "data" / "logs.json"


def _read_logs() -> List[dict]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        DB_PATH.write_text("[]")
    return json.loads(DB_PATH.read_text(encoding="utf-8"))


def _write_logs(logs: List[dict]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DB_PATH.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")


def db_all_logs() -> List[dict]:
    return _read_logs()


def db_add_log(entry: dict) -> dict:
    logs = _read_logs()
    new = {
        **entry,
        "id": f"log_{uuid.uuid4().hex[:12]}",
        "timestamp": date.today().isoformat(),
        "status": "pending",
    }
    logs.insert(0, new)
    _write_logs(logs)
    return new


def db_update_log(log_id: str, updates: dict) -> Optional[dict]:
    logs = _read_logs()
    for i, log in enumerate(logs):
        if log["id"] == log_id:
            logs[i] = {**log, **updates}
            _write_logs(logs)
            return logs[i]
    return None


# ── Date Arithmetic Helper ────────────────────────────────────────────────────

def days_between(date_str: str) -> Optional[int]:
    try:
        d = date.fromisoformat(date_str)
        return (date.today() - d).days
    except Exception:
        return None
