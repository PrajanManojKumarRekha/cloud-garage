"""Errors from real benchmarking. Kept apart from the runner so the job's failure rules can import them cheaply."""


class SandboxFailed(Exception):
    """The repository could not be read, or the baseline could not be built, started or measured. Trying again
    with the same repository and target would fail the same way, so the job does not retry."""


class SandboxUnavailable(Exception):
    """The sandbox backend or the repository source could not be reached. This may pass, so the job retries."""


class BuildFailed(Exception):
    """One variant's image did not build; the message is a short, plain reason."""


class StartFailed(Exception):
    """One variant's sandbox did not start (for example its seed command failed); the message says why."""


class BackendUnavailable(Exception):
    """The sandbox backend (for example the Docker engine) could not be reached."""


class SourceNotFound(Exception):
    """The repository or ref does not exist, or the user may not read it."""


class SourceUnavailable(Exception):
    """The repository source (the Repository Integration Service or the provider behind it) could not be reached."""
