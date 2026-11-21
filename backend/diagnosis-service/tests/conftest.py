"""Isolate unit tests from developer credentials and external providers."""

import ipaddress
import os
import socket
import threading

import pytest

from app.llm.client import LlmClient


class TestProvider(LlmClient):
    """A constructor-compatible provider substitute used only by tests."""

    __test__ = False

    def __init__(self, api_key: str, model: str, provider_name: str, request_timeout: float | None = None):
        self.api_key = api_key
        self.model_id = model
        self.provider_name = provider_name
        self.request_timeout = request_timeout

    async def complete(self, prompt: str) -> str:
        return f"{self.provider_name} test response"


@pytest.fixture(autouse=True)
def isolated_service(monkeypatch):
    """Apply before app imports; never load .env or use real provider clients."""
    for name in tuple(os.environ):
        if name.startswith("DIAGNOSIS_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("DIAGNOSIS_GEMINI_API_KEY", "test-only-gemini")
    monkeypatch.setenv("DIAGNOSIS_OPENAI_API_KEY", "test-only-openai")

    def block_network(*args, **kwargs):
        raise AssertionError("Unit tests must not open network connections")

    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_socketpair = socket.socketpair
    socketpair_state = threading.local()

    def is_socketpair_loopback(address):
        if not getattr(socketpair_state, "active", False):
            return False
        host = address[0] if isinstance(address, tuple) and address else None
        try:
            return ipaddress.ip_address(host).is_loopback
        except (TypeError, ValueError):
            return False

    def isolated_connect(sock, address):
        if is_socketpair_loopback(address):
            return original_connect(sock, address)
        return block_network()

    def isolated_connect_ex(sock, address):
        if is_socketpair_loopback(address):
            return original_connect_ex(sock, address)
        return block_network()

    def isolated_socketpair(*args, **kwargs):
        was_active = getattr(socketpair_state, "active", False)
        socketpair_state.active = True
        try:
            return original_socketpair(*args, **kwargs)
        finally:
            socketpair_state.active = was_active

    monkeypatch.setattr(socket.socket, "connect", isolated_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", isolated_connect_ex)
    monkeypatch.setattr(socket, "socketpair", isolated_socketpair)

    from app.llm import factory

    monkeypatch.setattr(
        factory, "GeminiProvider",
        lambda api_key, model: TestProvider(api_key, model, "gemini"),
    )
    monkeypatch.setattr(
        factory, "OpenAIProvider",
        lambda api_key, model, request_timeout=60: TestProvider(api_key, model, "openai", request_timeout),
    )
