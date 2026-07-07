from __future__ import annotations

from typing import Any, Dict, List, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.config import settings
from app.utils import prompts


class GroqChatClient:
    """
    Thin wrapper around LangChain's ChatOpenAI configured for Groq.

    This keeps all Groq-specific configuration in one place and exposes
    a few convenience helpers for common operations.
    """

    def __init__(self, model: Optional[str] = None) -> None:
        if not settings.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Please configure it in your environment."
            )

        self._llm = ChatOpenAI(
            api_key=settings.GROQ_API_KEY,
            model=model or settings.GROQ_MODEL,
            base_url=settings.GROQ_BASE_URL,
            temperature=0.2,
        )

    def _convert_messages(
        self, messages: List[Dict[str, str]] | List[BaseMessage]
    ) -> List[BaseMessage]:
        """
        Convert simple {role, content} dicts into LangChain message objects
        if needed.
        """

        if messages and isinstance(messages[0], BaseMessage):
            return messages  # type: ignore[return-value]

        converted: List[BaseMessage] = []
        for m in messages:  # type: ignore[assignment]
            role = m.get("role")
            content = m.get("content", "")
            if role == "system":
                converted.append(SystemMessage(content=content))
            elif role == "assistant":
                converted.append(AIMessage(content=content))
            else:
                converted.append(HumanMessage(content=content))
        return converted

    def chat(
        self, messages: List[Dict[str, str]] | List[BaseMessage]
    ) -> Dict[str, Any]:
        """
        Generic chat helper used by the /chat endpoint.

        Returns a dict with `role` and `content` for easy JSON serialization.
        """

        lc_messages = self._convert_messages(messages)
        response = self._llm.invoke(lc_messages)
        return {
            "role": "assistant",
            "content": response.content,
        }

    def chat_with_rag(
        self, messages: List[Dict[str, str]], context: str
    ) -> Dict[str, Any]:
        """
        Chat with RAG context: prepend a system message with the retrieved context.
        """
        if not context.strip():
            return self.chat(messages)
        system = (
            "Use the following context from the user's ingested documents to answer. "
            "If the context does not contain relevant information, say so and answer from general knowledge.\n\n"
            "Context:\n" + context.strip()
        )
        rag_messages = [{"role": "system", "content": system}] + messages
        return self.chat(rag_messages)

    def summarize(self, text: str, max_words: int = 300) -> str:
        """
        Summarize a larger body of text into a concise overview.
        """

        summary_prompt = prompts.SUMMARY_PROMPT.format(
            max_words=max_words,
            text=text,
        )
        messages: List[BaseMessage] = [
            SystemMessage(content="You are a careful research assistant."),
            HumanMessage(content=summary_prompt),
        ]
        response = self._llm.invoke(messages)
        return response.content

    def generate_report(self, notes: str) -> str:
        """
        Generate a structured markdown research report from raw notes.
        """

        report_prompt = prompts.REPORT_PROMPT.format(notes=notes)
        messages: List[BaseMessage] = [
            SystemMessage(content="You are a senior research analyst."),
            HumanMessage(content=report_prompt),
        ]
        response = self._llm.invoke(messages)
        return response.content

    def generate_podcast_script(self, report_markdown: str) -> str:
        """
        Turn a markdown report into a podcast-style script.
        """

        podcast_prompt = prompts.PODCAST_PROMPT.format(report=report_markdown)
        messages: List[BaseMessage] = [
            SystemMessage(content="You are a podcast host and script writer."),
            HumanMessage(content=podcast_prompt),
        ]
        response = self._llm.invoke(messages)
        return response.content

    def extract_insights(self, text: str) -> str:
        """
        Extract 3–5 key insights from text as bullet points.
        """
        prompt = (
            "Based on this content, list 3–5 key insights as short bullet points. "
            "Be concise.\n\n" + text
        )
        messages: List[BaseMessage] = [
            SystemMessage(content="You are a research analyst."),
            HumanMessage(content=prompt),
        ]
        response = self._llm.invoke(messages)
        return response.content

    @property
    def llm(self) -> ChatOpenAI:
        """Expose underlying LangChain chat model for advanced orchestration."""
        return self._llm


_groq_client: Optional[GroqChatClient] = None


def get_groq_client() -> GroqChatClient:
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqChatClient()
    return _groq_client


class _LazyGroqClient:
    """Proxy that lazily creates the real client on first use."""

    def __getattr__(self, name: str) -> Any:
        return getattr(get_groq_client(), name)


groq_client = _LazyGroqClient()

