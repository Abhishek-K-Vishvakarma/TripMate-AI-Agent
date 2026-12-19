"""Load destination guides and split them into section-level chunks."""
import re
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)

SECTION_HEADERS = [
    "VISA & ENTRY",
    "BEST TIME TO VISIT",
    "LOCAL CUSTOMS",
    "PACKING TIPS",
    "SAFETY & HEALTH",
]
TITLE_RE = re.compile(r"^DESTINATION GUIDE:\s*(?P<city>[^,]+),\s*(?P<country>.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    city: str
    country: str
    section: str
    source: str


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def chunk_document(raw_text: str, source: str) -> list[Chunk]:
    """Split one destination guide into one chunk per section."""
    text = raw_text.replace("\r\n", "\n").strip()
    match = TITLE_RE.search(text)
    if not match:
        raise ValueError(f"{source}: missing 'DESTINATION GUIDE: City, Country' title line")
    city = match.group("city").strip().title()
    country = match.group("country").strip().title()

    sections: dict[str, list[str]] = {}
    current = None
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped in SECTION_HEADERS:
            current = stripped
            sections[current] = []
        elif current is not None:  # lines before the first header (title, disclaimer) are skipped
            sections[current].append(line)

    chunks = []
    for header in SECTION_HEADERS:
        body = " ".join(" ".join(sections.get(header, [])).split())
        if not body:
            logger.warning("section missing or empty", extra={"source": source, "section": header})
            continue
        section_name = header.title()
        chunks.append(
            Chunk(
                id=f"{_slug(city)}-{_slug(header)}",
                text=f"{city}, {country} - {section_name}: {body}",
                city=city,
                country=country,
                section=section_name,
                source=source,
            )
        )
    return chunks


def load_chunks(data_dir: Path | None = None) -> list[Chunk]:
    """Load every .txt guide in data_dir. A bad file is logged and skipped, not fatal."""
    data_dir = data_dir or get_settings().data_dir
    all_chunks: list[Chunk] = []
    for path in sorted(data_dir.glob("*.txt")):
        try:
            raw = path.read_text(encoding="utf-8")
            if not raw.strip():
                raise ValueError("file is empty")
            all_chunks.extend(chunk_document(raw, source=path.name))
        except Exception as exc:
            logger.error("failed to load guide", extra={"source": path.name, "error": str(exc)})
    logger.info("guides loaded", extra={"chunks": len(all_chunks)})
    return all_chunks