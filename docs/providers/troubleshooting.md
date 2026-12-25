# LLM provider troubleshooting

## Confirm the provider-qualified model ID

A model name must match the provider expected by the configured client. Examples
used in this repository's configuration paths include:

- openai/gpt-4o for an OpenAI-compatible LiteLLM route.
- anthropic/claude-sonnet-4.5 for Anthropic through LiteLLM.
- ollama_cloud/gpt-oss:120b for Ollama Cloud.
- A local Ollama model name such as qwen2.5:72b with the configured local
  OLLAMA_API_BASE.

A provider mismatch can look like a model hang or an agent that does not invoke
tools. Check the exact provider prefix and model ID before changing agent logic.

## Verify endpoint configuration

For OpenAI-compatible gateways, verify all of the following:
1. The API base URL points to the provider's OpenAI-compatible endpoint.
2. The API key belongs to that provider.
3. The model identifier includes the expected provider prefix.
4. The server supports the API shape selected by CAI. Many compatible providers
   require Chat Completions rather than the Responses API.

For Ollama, confirm that the server is reachable at OLLAMA_API_BASE and that
the model is installed locally, or use the documented ollama_cloud/ prefix
for Ollama Cloud.

## Separate model API failures from tracing failures

A tracing 401 is not necessarily a model inference failure. Traces can be sent
to OpenAI independently of the configured model provider. Disable tracing or
configure a separate trace processor when the model provider does not supply
an OpenAI tracing key.

## Retry and error diagnostics

Set CAI_VERBOSE_LLM_RETRY=1 to display retry backoff messages. Set
CAI_HTTP_ERROR_BODY=1 temporarily to print provider response bodies for
400/401/429/5xx diagnosis. Provider response bodies can contain request details
or sensitive content; do not leave verbose body logging enabled in production.

A streamed LiteLLM completion should create one upstream completion request.
If the request fails because a tool-call ID is too long, the adapter truncates
the affected IDs and performs one retry.
