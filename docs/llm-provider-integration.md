# LLM Provider Integration Design (SCRUM-51)

**Status**: Design phase (before implementation)  
**Date**: 2026-10-25  
**Ticket**: SCRUM-51 – Implement Primary Provider and Fallback Flow  
**Owner**: Kripa Paudel

---

## Overview

The Diagnosis Service uses real LLM providers to analyze project bottlenecks. This document defines the provider strategy, fallback flow, timeout behavior, error handling, and credential configuration so the implementation is clear and testable.

**Core principle**: Never return a runtime mock diagnosis to users. If both providers are unavailable, return a clear service-unavailable error.

---

## Provider Order

### Primary Provider: Google Gemini

- **Service**: Google AI Studio / Vertex AI (Google Cloud)
- **Model**: `gemini-3.8-flash`
- **Why**: Fast, cost-effective, and reliable for structured analysis tasks.
- **Model override**: Set `GEMINI_MODEL` environment variable to use a different model (e.g., `gemini-1.5-pro` for higher quality).
- **API key environment variable**: `GEMINI_API_KEY`
- **Note**: Verify model availability and account access before deployment.

### Secondary Provider: OpenAI

- **Service**: OpenAI API
- **Model**: `gpt-6.1-sol`
- **Why**: Independent infrastructure reduces correlation failure risk; widely tested with structured prompts.
- **Model override**: Set `OPENAI_MODEL` environment variable to use a different model (e.g., `gpt-4o` for compatibility).
- **API key environment variable**: `OPENAI_API_KEY`
- **Note**: Verify model availability and account access before deployment.

---

## Fallback Triggers

The service uses the secondary (OpenAI) provider when the primary (Gemini) encounters **eligible errors**.

### Errors That Trigger Fallback

The following errors indicate provider unavailability and trigger a fallback attempt:

- **Connection errors**: DNS failure, connection refused, network unreachable.
- **Timeout errors**: Request takes longer than the per-provider timeout (see "Timeout & Deadline Policy" below).
- **HTTP 429 (Too Many Requests)**: Rate limit hit; provider is temporarily unavailable.
- **HTTP 500 (Internal Server Error)**: Provider internal error; may be transient.
- **HTTP 502 (Bad Gateway)**: Provider gateway error; may be transient.
- **HTTP 503 (Service Unavailable)**: Provider explicitly unavailable.
- **HTTP 504 (Gateway Timeout)**: Provider gateway timeout; may be transient.

### Errors That Do NOT Trigger Fallback

The following errors indicate a problem with the request itself or the caller's credentials, not provider unavailability. Falling back would not help:

- **HTTP 400 (Bad Request)**: Invalid request format (malformed JSON, missing required fields).
- **HTTP 401 (Unauthorized)**: Invalid or missing API key; fallback will also fail with same error.
- **HTTP 403 (Forbidden)**: Access denied (wrong account, insufficient quota, security policy).
- **HTTP 404 (Not Found)**: Model not found or endpoint does not exist.
- **Safety refusal**: Provider declined to answer due to content policy (e.g., harmful content). This is a policy decision, not unavailability.
- **Unsupported model**: The configured model ID does not exist (e.g., `GEMINI_MODEL=invalid-model`).

When these errors occur, the Diagnosis Service immediately returns a clear error to the caller. It does not attempt the secondary provider.

---

## Timeout & Deadline Policy

The service enforces strict timeout limits to prevent slow responses from blocking diagnosis requests.

### Per-Provider Timeout

- **Limit**: 30 seconds per provider attempt.
- **Applies to**: Gemini request, and separately to OpenAI request if Gemini times out or fails.
- **Behavior**: If a provider request exceeds 30 seconds, it is cancelled and treated as a timeout error (triggers fallback if eligible).
- **SDK behavior**: The `google-generativeai` and `openai` Python SDKs have built-in automatic retries. The per-provider timeout of 30 seconds applies to the total request, including any retries the SDK performs. The application does not perform additional retries on top of the SDK's built-in behavior.

### Overall Deadline

- **Limit**: 60 seconds from the initial request to response.
- **Applies to**: The entire fallback sequence: Gemini attempt + OpenAI attempt (if needed).
- **Behavior**: If the overall deadline is exceeded before either provider succeeds, the service returns a service-unavailable error.
- **Rationale**: Ensures the caller receives a response (not an indefinite hang), even if both providers are slow or retrying.

### Same-Provider Retry

- **Policy**: No retries on the same provider. If Gemini times out or fails on an eligible error, proceed directly to OpenAI. Do not retry Gemini.
- **Rationale**: Prevents wasting time on a provider that is already slow or down; fail fast and try the backup.

---

## Credential Configuration

API keys are never committed to the repository and are provided at runtime through environment variables.

### Local Development

1. **Create a `.env` file** in the repository root:
   ```
   DIAGNOSIS_GEMINI_API_KEY=your-gemini-api-key-here
   DIAGNOSIS_OPENAI_API_KEY=your-openai-api-key-here
   ```

2. **`.env` is gitignored** — it will not be committed.

3. **Docker Compose** passes these variables to the Diagnosis Service container:
   ```yaml
   services:
     diagnosis-service:
       environment:
         - DIAGNOSIS_GEMINI_API_KEY=${DIAGNOSIS_GEMINI_API_KEY}
         - DIAGNOSIS_OPENAI_API_KEY=${DIAGNOSIS_OPENAI_API_KEY}
   ```

4. **Load the environment** before running Compose:
   ```bash
   export $(cat .env | xargs)
   docker compose up -d
   ```

   Or use a shell that reads `.env` automatically (many tools do).

### Azure Deployment

1. **Key Vault secrets** (configured by Trey in SCRUM-94):
   - `gemini-api-key` → `DIAGNOSIS_GEMINI_API_KEY`
   - `openai-api-key` → `DIAGNOSIS_OPENAI_API_KEY`

2. **Container Apps** exposes these as environment variables in the pod.

3. **Coordination**: Trey's SCRUM-94 handles provisioning; the Diagnosis Service reads the variables at startup and fails loudly if they are missing.

### Credential Security

- **Never log API keys** or credentials in any form.
- **Never include in error messages** returned to the client.
- **Never bake into Docker images**.
- **At startup**, validate that both `GEMINI_API_KEY` and `OPENAI_API_KEY` are set and non-empty. If missing, raise a clear error and refuse to start.

---

## Error Responses to Callers

When the Diagnosis Service cannot provide a real LLM response, it returns a clear error to the caller.

### Service Unavailable (Both Providers Failed or Timed Out)

**HTTP 503 Service Unavailable**

```json
{
  "status": "error",
  "message": "LLM service unavailable. Both primary (Gemini) and secondary (OpenAI) providers are currently unavailable.",
  "details": {
    "primary_error": "timeout exceeded (30s)",
    "secondary_error": "timeout exceeded (30s)"
  }
}
```

### Invalid Request / Configuration Error

**HTTP 400 Bad Request** (if the request is malformed)  
**HTTP 401 Unauthorized** (if credentials are invalid)  
**HTTP 403 Forbidden** (if access is denied)

Return the provider's error message (sanitized to not expose internal details) with a clear explanation of what went wrong.

### Safety Refusal

If a provider declines to answer due to content policy:

**HTTP 400 Bad Request**

```json
{
  "status": "error",
  "message": "The LLM provider declined to respond due to content policy restrictions.",
  "details": {
    "provider": "gemini",
    "reason": "safety filter"
  }
}
```

---

## Provider Attribution

When a diagnosis is successfully generated, the Diagnosis Service records which provider answered the request.

- **Location**: Diagnosis result metadata (database field `llm_provider`).
- **Values**: `"gemini"` or `"openai"`.
- **Logged**: Service logs include which provider was used (without credential details).
- **Visible to users**: Optional — the frontend or API can display "Generated using Gemini" if desired for transparency.

---

## Implementation Notes

### LlmClient Interface (from SCRUM-89)

The existing async interface must remain unchanged:

```python
async def complete(self, prompt: str) -> str:
    """
    Send a prompt to an LLM and return the response.
    Raises LlmServiceUnavailable if no provider can answer.
    """
```

The fallback coordinator implements this interface and handles provider selection and retry logic internally.

### Configuration at Startup

The service reads configuration once at startup:
- `GEMINI_API_KEY`, `OPENAI_API_KEY`
- Optional: `GEMINI_MODEL`, `OPENAI_MODEL` (default to `gemini-3.8-flash`, `gpt-6.1-sol`)
- Optional: `LLM_TIMEOUT_PER_PROVIDER` (default 30 seconds)
- Optional: `LLM_TIMEOUT_OVERALL` (default 60 seconds)

If required keys are missing, the service logs the error and refuses to start.

### Logging

- **Success**: Log `provider=gemini|openai, duration_ms=1234` (no prompt or response body).
- **Failure**: Log `provider=gemini|openai, error=timeout|rate_limit|..., fallback_attempted=true|false`.
- **Configuration**: Log which models are configured and a validity check (do not log keys).

---

## Testing Strategy

### Unit Tests (SCRUM-51)

1. **Primary provider success**: Gemini responds with a valid diagnosis.
2. **Primary provider timeout → Fallback success**: Gemini times out; OpenAI succeeds.
3. **Primary provider 429 (rate limit) → Fallback success**: Gemini rate limited; OpenAI succeeds.
4. **Primary provider 500 → Fallback success**: Gemini internal error; OpenAI succeeds.
5. **Both providers timeout**: Both exceed the 30s per-provider timeout; service returns 503.
6. **Overall deadline exceeded**: Requests drag on past 60s; service returns 503.
7. **Invalid credential**: Gemini fails with 401; no fallback; service returns 401.
8. **Unsupported model**: Gemini fails with 404 model not found; no fallback; service returns 400.
9. **Safety refusal**: Gemini declines due to content policy; no fallback; service returns 400.
10. **Provider attribution**: Success is recorded with correct provider name.
11. **No mock diagnoses**: Mock client is not used; all paths return real or error, never fake.

### Integration Tests (coordinated with SCRUM-53)

- Full diagnosis workflow with real or mocked provider responses.
- End-to-end testing of the fallback flow under various failure modes.

---

## References

- **SCRUM-89**: Python service skeleton and LLM interface (completed)
- **SCRUM-94** (Trey): Azure deployment and Key Vault setup
- **SCRUM-98** (Prajan): Spec compilation (consumes LlmClient)
- **SCRUM-99** (Prajan): Recommendation generation (consumes LlmClient)
- **SCRUM-53**: Fallback test coverage (coordinates with this design)

---

## Sign-Off

**Design approved by**: Kripa Paudel  
**Date**: 2026-10-25  
**Next step**: Proceed to Commit 2 (dependencies and configuration)
