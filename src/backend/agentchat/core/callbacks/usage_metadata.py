import threading
import time
from typing import Any
from loguru import logger
from typing_extensions import override
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage
from langchain_core.messages.ai import UsageMetadata, add_usage
from langchain_core.outputs import ChatGeneration, LLMResult

from agentchat.database import SystemUser
from agentchat.api.services.usage_stats import UsageStatsService
from agentchat.utils.contexts import get_user_id_context, get_agent_name_context


class UsageMetadataCallbackHandler(BaseCallbackHandler):
    """
    Callback Handler that tracks AIMessage.usage_metadata.
    """

    def __init__(self) -> None:
        """Initialize the UsageMetadataCallbackHandler."""
        super().__init__()
        self._lock = threading.Lock()
        self.usage_metadata: dict[str, UsageMetadata] = {}
        self._llm_start_times: dict[str, float] = {}

    @override
    def __repr__(self) -> str:
        return str(self.usage_metadata)

    @override
    def on_llm_start(self, serialized: dict[str, Any], prompts: list[str], **kwargs: Any) -> None:
        run_id = str(kwargs.get("run_id") or "")
        if run_id:
            self._llm_start_times[run_id] = time.perf_counter()

    @override
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        """Collect token usage."""
        # Check for usage_metadata (langchain-core >= 0.2.2)
        try:
            generation = response.generations[0][0]
        except IndexError:
            generation = None

        usage_metadata = None
        model_name = None
        if isinstance(generation, ChatGeneration):
            try:
                message = generation.message
                if isinstance(message, AIMessage):
                    usage_metadata = message.usage_metadata
                    model_name = message.response_metadata.get("model_name")
            except AttributeError:
                pass

        latency_ms = None
        run_id = str(kwargs.get("run_id") or "")
        start = self._llm_start_times.pop(run_id, None) if run_id else None
        if start is not None:
            latency_ms = int((time.perf_counter() - start) * 1000)

        # update shared state behind lock
        if usage_metadata and model_name:
            with self._lock:
                if model_name not in self.usage_metadata:
                    self.usage_metadata[model_name] = usage_metadata
                else:
                    self.usage_metadata[model_name] = add_usage(
                        self.usage_metadata[model_name], usage_metadata
                    )
                self.record_token_usage(model_name, usage_metadata, latency_ms)

    def record_token_usage(self, model_name, usage_metadata, latency_ms=None):
        user_id = get_user_id_context()
        agent_name = get_agent_name_context()

        record = {
            'model': model_name,
            "agent": agent_name,
            "user_id": user_id or SystemUser,
            'input_tokens': usage_metadata.get("input_tokens", 0),
            'output_tokens': usage_metadata.get("output_tokens", 0),
            'latency_ms': latency_ms,
        }
        logger.info(
            f"{model_name} cost input tokens: {usage_metadata.get('input_tokens')}, "
            f"output tokens: {usage_metadata.get('output_tokens')}, latency_ms: {latency_ms}"
        )

        UsageStatsService.sync_create_usage_stats(**record)
