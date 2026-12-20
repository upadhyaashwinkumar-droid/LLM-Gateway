import csv
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)
LOG_FILE = "monitoring_logs.csv"
FIELDS = ["timestamp", "provider", "model", "latency_ms", "status", "error", "fallback", "fallback_to"]
LEGACY_FIELDS = FIELDS[:6]


def _upgrade_csv(path: Path) -> None:
    """Add fallback columns while retaining every existing monitoring row."""
    with path.open("r", newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames == FIELDS:
            return
        rows = list(reader)
    fd, temp_name = tempfile.mkstemp(dir=str(path.parent), suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=FIELDS)
            writer.writeheader()
            for row in rows:
                writer.writerow({field: row.get(field, "") for field in FIELDS})
        os.replace(temp_name, path)
    except OSError:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def record_request(provider, model, latency, status, error=None, fallback="", fallback_to=""):
    path = Path(LOG_FILE)
    try:
        if path.exists() and path.stat().st_size:
            _upgrade_csv(path)
        needs_header = not path.exists() or path.stat().st_size == 0
        with path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            if needs_header:
                writer.writeheader()
            writer.writerow({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "provider": provider,
                "model": model,
                "latency_ms": round(latency, 2),
                "status": status,
                "error": str(error) if error else "",
                "fallback": fallback,
                "fallback_to": fallback_to,
            })
    except (OSError, csv.Error):
        logger.exception("Could not write monitoring log")
