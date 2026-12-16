"""Safe failures raised by the generation feature."""


class GenerationError(Exception):
    """Base error carrying only client-safe response metadata."""

    status_code = 502
    problem_type = "generation-failed"
    title = "Generation failed"
    detail = "The model provider failed to generate a response."
    headers: dict[str, str] | None = None


class GenerationUnavailableError(GenerationError):
    status_code = 503
    problem_type = "generation-unavailable"
    title = "Generation unavailable"
    detail = "The configured model provider could not be reached."


class GenerationEndpointGoneError(GenerationUnavailableError):
    """The provider reports that the configured inference endpoint is gone."""

    problem_type = "generation-endpoint-gone"
    title = "Generation endpoint unavailable"
    detail = (
        "The NVIDIA API returned 410 Gone for this request. Verify the configured "
        "model ID and that the NVIDIA API key can access its inference endpoint."
    )


class GenerationRateLimitedError(GenerationError):
    status_code = 429
    problem_type = "generation-rate-limited"
    title = "Generation rate limited"
    detail = "The model provider is temporarily rate limiting requests."


class InvalidGenerationRequestError(GenerationError):
    status_code = 422
    problem_type = "invalid-generation-request"
    title = "Generation request is unsupported"
    detail = "The configured model provider cannot process this request."


class GenerationAuthenticationError(GenerationError):
    status_code = 401
    problem_type = "generation-authentication-required"
    title = "Generation authentication required"
    detail = "A valid API key is required for this endpoint."
    headers = {"WWW-Authenticate": "ApiKey"}
