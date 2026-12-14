"""Logging for the Diagnosis Service process."""

import logging


def configure_logging() -> None:
    """Send this service's INFO logs (variants measured, why a job failed) to stderr, where the container
    platform collects them. Libraries stay at WARNING. Does nothing when logging is already set up, as under
    pytest."""
    root = logging.getLogger()
    if root.handlers:
        return
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
