"""The language model client: any provider that offers the OpenAI Chat Completions API."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

import openai
from openai import AsyncOpenAI
from opentelemetry import trace
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

logger = logging.getLogger("devpilot.llm")
tracer = trace.get_tracer("devpilot.llm")

UsageCallback = Callable[[str, str, int, int], Awaitable[None]]


class AgentError(Exception):
    """A failure whose message is safe and useful to show to the person who started the run."""


class InvalidOutput(AgentError):
    pass


def explain(exc: openai.OpenAIError) -> str:
    match exc:
        case openai.AuthenticationError() | openai.PermissionDeniedError():
            return "The AI provider refused the API key. Check OPENAI_API_KEY in api/.env."
        case openai.RateLimitError():
            return "The AI provider's rate limit or credit is used up. Check the provider account, then try again."
        case openai.APITimeoutError():
            return "The AI provider took too long to answer. Try again, or send less text."
        case openai.APIConnectionError():
            return "The AI provider could not be reached. Check the connection and OPENAI_BASE_URL."
        case openai.NotFoundError():
            return "The AI provider does not know this model. Check OPENAI_MODEL in api/.env."
        case openai.LengthFinishReasonError():
            return "The answer was longer than the limit and was cut off. Send less text at once."
        case openai.BadRequestError():
            return "The AI provider rejected the request. The text may be too long, or the model may not support it."
        case _:
            return "The AI provider returned an error. Try again shortly."


class LLM:
    def __init__(self, on_usage: UsageCallback) -> None:
        settings = get_settings()
        if settings.openai_api_key is None:
            raise AgentError("No AI provider is configured. Add OPENAI_API_KEY to api/.env and restart.")
        self.model = settings.openai_model
        self.calls = 0
        self.max_calls = settings.agent_max_model_calls
        self.max_output = settings.ai_max_output_tokens
        self.on_usage = on_usage
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url=settings.openai_base_url or None,
            timeout=settings.ai_timeout_seconds,
            # Retries connection errors, 429 and 5xx answers with increasing delays.
            max_retries=settings.ai_max_retries,
        )

    async def close(self) -> None:
        await self.client.close()

    async def _call(self, agent: str, method: str, **request: Any) -> Any:
        if self.calls >= self.max_calls:
            raise AgentError("The run reached its limit of model calls before it finished.")
        self.calls += 1
        with tracer.start_as_current_span(f"chat {self.model}") as span:
            # Prompts and answers are not recorded, because they can hold private code.
            span.set_attribute("gen_ai.operation.name", "chat")
            span.set_attribute("gen_ai.provider.name", "openai")
            span.set_attribute("gen_ai.request.model", self.model)
            span.set_attribute("devpilot.agent", agent)
            try:
                completions = self.client.chat.completions
                response = await getattr(completions, method)(
                    model=self.model, max_completion_tokens=self.max_output, **request
                )
            except openai.OpenAIError as exc:
                span.set_attribute("error.type", type(exc).__name__)
                logger.warning("model call failed agent=%s error=%s", agent, type(exc).__name__)
                if isinstance(exc, openai.LengthFinishReasonError) and exc.completion.usage:
                    usage = exc.completion.usage
                    await self.on_usage(agent, self.model, usage.prompt_tokens, usage.completion_tokens)
                raise AgentError(explain(exc)) from exc
            usage = response.usage
            sent, received = (usage.prompt_tokens, usage.completion_tokens) if usage else (0, 0)
            span.set_attribute("gen_ai.usage.input_tokens", sent)
            span.set_attribute("gen_ai.usage.output_tokens", received)
        await self.on_usage(agent, self.model, sent, received)
        if not response.choices:
            raise AgentError("The AI provider returned an empty answer. Try again.")
        return response.choices[0].message

    async def structured[R: BaseModel](self, agent: str, messages: list[Any], schema: type[R]) -> R:
        """Asks for an answer in the given schema and validates it."""
        try:
            message = await self._call(agent, "parse", messages=messages, response_format=schema)
        except ValidationError as exc:
            # The client validates while it parses, so usage of this one call is not reported.
            raise InvalidOutput("The model's answer did not have the expected structure.") from exc
        if message.refusal:
            raise AgentError("The model declined this request.")
        if message.parsed is None:
            raise InvalidOutput("The model's answer did not have the expected structure.")
        return message.parsed

    async def with_tools(self, agent: str, messages: list[Any], tools: list[Any]) -> Any:
        return await self._call(agent, "create", messages=messages, tools=tools)
