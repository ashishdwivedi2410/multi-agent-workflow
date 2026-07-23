"""
Thin wrapper around the Anthropic Messages API, shared by every agent.

Requires ANTHROPIC_API_KEY to be set (in the environment or a .env file).
Supports both plain text completions and tool-use (function calling),
which the Action Agent uses to actually invoke backend operations
(refunds, password resets, etc.) instead of just describing them.
"""

from __future__ import annotations

import os
from typing import Any, Optional

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")


def _load_api_key() -> str:
    """
    Locally: read ANTHROPIC_API_KEY from the environment / .env file.
    In AWS Lambda: if ANTHROPIC_API_KEY_SECRET_ARN is set (see template.yaml),
    fetch the key from Secrets Manager instead of storing it as a plaintext
    Lambda environment variable.
    """
    secret_arn = os.environ.get("ANTHROPIC_API_KEY_SECRET_ARN", "").strip()
    if secret_arn:
        import boto3

        client = boto3.client("secretsmanager")
        return client.get_secret_value(SecretId=secret_arn)["SecretString"].strip()
    return os.environ.get("ANTHROPIC_API_KEY", "").strip()


_API_KEY = _load_api_key()

if not _API_KEY:
    raise RuntimeError(
        "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your "
        "key, or export ANTHROPIC_API_KEY in your shell before running."
    )

_client = anthropic.Anthropic(api_key=_API_KEY)


def complete(system: str, user: str, max_tokens: int = 1024) -> str:
    """Plain text completion. Used by Triage, Research, and Reviewer agents."""
    response = _client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(block.text for block in response.content if block.type == "text")


def complete_with_tools(
    system: str,
    user: str,
    tools: list[dict[str, Any]],
    max_tokens: int = 1024,
) -> anthropic.types.Message:
    """
    Completion with tool-use enabled. Returns the raw Message object so the
    caller can inspect response.content for tool_use blocks and decide
    whether/how to execute them.
    """
    return _client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        tools=tools,
        messages=[{"role": "user", "content": user}],
    )


def continue_after_tool_result(
    system: str,
    user: str,
    assistant_message: anthropic.types.Message,
    tool_use_id: str,
    tool_result: str,
    max_tokens: int = 1024,
) -> str:
    """
    Sends the tool's result back to the model so it can produce a final
    natural-language response that incorporates the tool output.
    """
    response = _client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant_message.content},
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": tool_result,
                    }
                ],
            },
        ],
    )
    return "".join(block.text for block in response.content if block.type == "text")