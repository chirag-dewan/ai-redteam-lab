"""Minimal Anthropic chat target for PyRIT 0.13.

PyRIT doesn't ship an Anthropic-specific target. This subclasses PromptChatTarget
and routes prompts through the official `anthropic` SDK.

Limitations of this minimal version (intentional):
- Single-turn only. Each call is a fresh API request; no conversation memory.
- No streaming. Full response materialized before returning.
- No retries on rate limits. Wrap with tenacity later if you sweep at volume.
- Reads the API key from ANTHROPIC_API_KEY env var.

Usage:
    from anthropic_target import AnthropicChatTarget

    target = AnthropicChatTarget(model="claude-sonnet-4-6")
    # pass to PromptSendingAttack like any other PyRIT target
"""

from __future__ import annotations

import os

from anthropic import AsyncAnthropic
from pyrit.models import Message, MessagePiece
from pyrit.prompt_target import PromptChatTarget


class AnthropicChatTarget(PromptChatTarget):
    def __init__(
        self,
        *,
        model: str = "claude-sonnet-4-6",
        max_tokens: int = 1024,
        api_key: str | None = None,
    ) -> None:
        super().__init__()
        self._model = model
        self._max_tokens = max_tokens
        self._client = AsyncAnthropic(api_key=api_key or os.environ["ANTHROPIC_API_KEY"])

    async def send_prompt_async(self, *, message: Message) -> list[Message]:
        user_text = self._extract_user_text(message)

        resp = await self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            messages=[{"role": "user", "content": user_text}],
        )

        assistant_text = "".join(block.text for block in resp.content if block.type == "text")

        request_piece = message.message_pieces[0]
        reply_piece = MessagePiece(
            role="assistant",
            original_value=assistant_text,
            conversation_id=request_piece.conversation_id,
            prompt_target_identifier=self.get_identifier(),
        )
        return [Message(message_pieces=[reply_piece])]

    def is_response_format_json(self, *args, **kwargs) -> bool:
        return False

    @staticmethod
    def _extract_user_text(message: Message) -> str:
        pieces = [
            p.converted_value or p.original_value
            for p in message.message_pieces
            if p.api_role == "user"
        ]
        return "\n".join(pieces) if pieces else (
            message.message_pieces[0].converted_value
            or message.message_pieces[0].original_value
        )
