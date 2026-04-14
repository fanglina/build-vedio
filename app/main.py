import argparse
import logging
from pathlib import Path

from app.config import get_config
from app.services.batch_service import process_batch
from app.utils import configure_logging

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Batch generate book short-video assets")
    parser.add_argument("--input", default=None, help="Path to CSV/XLSX task file")
    parser.add_argument("--task-id", default=None, help="Only process one task id")
    parser.add_argument("--force", action="store_true", help="Re-run tasks even if status is done")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = get_config()
    log_path = configure_logging(config.logs_path)
    logger.info("Logging to %s", log_path)

    results = process_batch(excel_path=args.input, task_id=args.task_id, force=args.force)
    done = sum(1 for item in results if item.status == "done")
    failed = len(results) - done
    logger.info("Batch finished. done=%s failed=%s", done, failed)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
