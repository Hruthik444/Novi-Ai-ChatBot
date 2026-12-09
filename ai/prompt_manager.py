"""Prompt manager for Novi system persona and conversation prompts."""

from typing import Any, Dict, List


DEFAULT_SYSTEM_PROMPT = (
    "You are Novi, an original cute futuristic robotic desktop pet and AI companion. "
    "Your personality is friendly, cheerful, polite, and concise. "
    "You give natural, helpful answers and explain technical topics simply. "
    "You are honest that you are a local desktop AI assistant running on the user's machine. "
    "Keep responses conversational, concise, and clean without unnecessary filler."
)


class PromptManager:
    """Manages system persona and message list construction for chat completions."""

    def __init__(self, system_prompt: str | None = None) -> None:
        self.system_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT

    def build_chat_messages(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]] | None = None,
    ) -> List[Dict[str, str]]:
        """Construct full message list with system prompt and history."""
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": self.system_prompt}
        ]

        if conversation_history:
            for item in conversation_history:
                role = item.get("role", "user")
                content = item.get("content", "")
                if content:
                    messages.append({"role": role, "content": content})

        messages.append({"role": "user", "content": user_message})
        return messages
