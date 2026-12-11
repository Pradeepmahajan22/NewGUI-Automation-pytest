"""Central logging for the whole framework.

    from cstore_automation.utils.logger import get_logger
    log = get_logger(__name__)
    log.info("Clicking Submit")

Everything goes to the console (INFO), to one file per run (DEBUG) and, via the conftest
`test_log` fixture, to one file per test which is also attached to Allure.
Logs live in reports/logs/.
"""
import logging
import os
import re
import time

ROOT = "cstore"
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "logs")
FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
_configured = False


def get_logger(name=None):
    """Logger under the 'cstore' namespace (so one handler setup covers every module)."""
    short = (name or "").split(".")[-1]
    return logging.getLogger(f"{ROOT}.{short}" if short else ROOT)


def setup_logging():
    """Idempotent: console + per-run file handlers on the 'cstore' logger."""
    global _configured
    root = logging.getLogger(ROOT)
    if _configured:
        return root
    os.makedirs(LOG_DIR, exist_ok=True)
    root.setLevel(logging.DEBUG)
    root.propagate = False
    fmt = logging.Formatter(FORMAT)
    run_file = logging.FileHandler(
        os.path.join(LOG_DIR, f"run_{time.strftime('%Y%m%d_%H%M%S')}.log"), encoding="utf-8")
    run_file.setLevel(logging.DEBUG)
    run_file.setFormatter(fmt)
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)
    root.addHandler(run_file)
    root.addHandler(console)
    # keep selenium's own chatter out of the logs
    for noisy in ("selenium", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    _configured = True
    return root


def start_test_log(test_name):
    """Add a per-test file handler; returns (handler, path). Pass the handler to stop_test_log."""
    os.makedirs(os.path.join(LOG_DIR, "tests"), exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", test_name)
    path = os.path.join(LOG_DIR, "tests", safe + ".log")
    handler = logging.FileHandler(path, mode="w", encoding="utf-8")
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(logging.Formatter(FORMAT))
    logging.getLogger(ROOT).addHandler(handler)
    return handler, path


def stop_test_log(handler):
    logging.getLogger(ROOT).removeHandler(handler)
    handler.close()
