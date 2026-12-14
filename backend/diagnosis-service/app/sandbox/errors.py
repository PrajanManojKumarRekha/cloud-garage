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


class SourceCredentialsMissing(SourceNotFound):
    """The user has no usable connection to the repository's provider: never linked, revoked or expired."""


class SourceRefNotFound(SourceNotFound):
    """The repository, or the branch, tag or commit asked for, does not exist (or the user may not read it)."""


class SourceTooLarge(SourceNotFound):
    """The repository archive is larger than the sandbox will download."""


class RepositoryNeedsReconnect(SandboxFailed):
    """The repository could not be read because the user's provider connection must be renewed."""


class RepositoryRefNotFound(SandboxFailed):
    """The repository, branch, tag or commit to benchmark was not found."""


class RepositoryTooLarge(SandboxFailed):
    """The repository is larger than the sandbox will download."""
