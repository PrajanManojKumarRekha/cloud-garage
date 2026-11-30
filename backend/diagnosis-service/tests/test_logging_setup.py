"""The service's own INFO logs (variants measured, jobs failed and why) reach stdout/stderr in a container."""
import logging

from app.logging_setup import configure_logging


def test_app_info_logs_get_a_handler_and_library_noise_stays_at_warning():
    root, app_logger = logging.getLogger(), logging.getLogger("app")
    saved = (list(root.handlers), root.level, app_logger.level)
    root.handlers.clear()
    try:
        configure_logging()

        assert root.handlers, "a handler must exist so records are written somewhere"
        assert root.level == logging.WARNING
        assert app_logger.getEffectiveLevel() == logging.INFO
        assert logging.getLogger("app.sandbox.runner").isEnabledFor(logging.INFO)
        assert not logging.getLogger("azure.core").isEnabledFor(logging.INFO)
    finally:
        root.handlers[:] = saved[0]
        root.setLevel(saved[1])
        app_logger.setLevel(saved[2])


def test_an_existing_logging_setup_is_left_alone():
    root = logging.getLogger()
    marker = logging.NullHandler()
    saved = (list(root.handlers), root.level)
    root.handlers[:] = [marker]
    try:
        configure_logging()

        assert root.handlers == [marker]
    finally:
        root.handlers[:] = saved[0]
        root.setLevel(saved[1])
