
import os
import httpx
from dotenv import load_dotenv


load_dotenv()

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")

NVIDIA_BASE_URL = os.getenv(
    "NVIDIA_BASE_URL",
    "https://integrate.api.nvidia.com/v1",
)

NVIDIA_MODEL = os.getenv(
    "NVIDIA_MODEL",
    "nvidia/nemotron-3.5-lightning-30b-a3b",
)


def call_nvidia_with_usage(messages, temperature=0.2, max_tokens=1000):
    """Send messages to NVIDIA and return response with token usage."""

    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY is missing from the .env file.")

    url = f"{NVIDIA_BASE_URL.rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": NVIDIA_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {
            "enable_thinking": False
        },
    }

    response = httpx.post(
        url,
        headers=headers,
        json=payload,
        timeout=90.0,
    )

    response.raise_for_status()

    result = response.json()

    choices = result.get("choices") or []

    if not choices:
        raise ValueError(
            f"NVIDIA returned no choices. Response: {str(result)[:500]}"
        )

    choice = choices[0]
    message = choice.get("message") or {}
    content = message.get("content")

    usage = result.get("usage") or {}

    if isinstance(content, str):
        content = content.strip()

    if not content:
        reasoning = message.get("reasoning_content") or ""

        print("\nNVIDIA DEBUG INFORMATION")
        print("Model:", NVIDIA_MODEL)
        print("Finish reason:", choice.get("finish_reason"))
        print("Prompt tokens:", usage.get("prompt_tokens", 0))
        print("Completion tokens:", usage.get("completion_tokens", 0))
        print("Total tokens:", usage.get("total_tokens", 0))
        print("Reasoning content length:", len(reasoning))
        print("Message keys:", list(message.keys()))

        raise ValueError(
            "NVIDIA returned empty assistant content. "
            f"Finish reason: {choice.get('finish_reason')}. "
            f"Reasoning content length: {len(reasoning)}. "
            "Check the NVIDIA model response and token limits."
        )

    return {
        "content": content,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
    }


def call_nvidia(messages, temperature=0.2, max_tokens=1000):
    """Send messages to NVIDIA and return only the assistant response."""

    result = call_nvidia_with_usage(
        messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    return result["content"]


def nvidia_planner(messages):
    """Planner function compatible with run_agent()."""

    return call_nvidia(messages)
