"""Safe Groq API connectivity check for Roomio.

Reads GROQ_API_KEY from process environment or the project's .env using
python-decouple. Sends no student data and never prints the API key.
"""

import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from decouple import config


def main() -> int:
    api_key = config("GROQ_API_KEY", default="").strip()
    base_url = config(
        "GROQ_BASE_URL", default="https://api.groq.com/openai/v1"
    ).rstrip("/")
    model = config("GROQ_MODEL", default="openai/gpt-oss-120b").strip()
    timeout = config("GROQ_TIMEOUT", default=45, cast=int)

    if not api_key:
        print("ERROR: GROQ_API_KEY is missing from .env/environment.")
        return 2

    schema = {
        "type": "object",
        "properties": {
            "ok": {"type": "boolean"},
            "message": {"type": "string"},
        },
        "required": ["ok", "message"],
        "additionalProperties": False,
    }

    # GPT-OSS is a reasoning model. The previous test limited the entire
    # completion to 120 tokens, which can be exhausted by reasoning before
    # the final JSON is generated. Give it a larger completion budget and
    # keep reasoning effort low for this simple connectivity check.
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": (
                    "This is a simple Roomio API connectivity test. "
                    "Return exactly one JSON object matching the supplied schema. "
                    "Set ok to true and message to a short Persian sentence "
                    "confirming that the connection works. Do not include "
                    "secrets or personal data."
                ),
            }
        ],
        "max_completion_tokens": 2048,
        "temperature": 0.2,
        "reasoning_effort": "low",
        "reasoning_format": "hidden",
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "roomio_groq_connection_test",
                "strict": True,
                "schema": schema,
            },
        },
    }

    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "RoomioBackend/1.0",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
        data = json.loads(raw)
        content = data["choices"][0]["message"]["content"]
        if not content:
            print("ERROR: Groq returned an empty message content.")
            print("Finish reason:", data.get("choices", [{}])[0].get("finish_reason"))
            print("Usage:", data.get("usage"))
            return 1
        result = json.loads(content)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"ERROR: Groq returned HTTP {exc.code}.")
        print(body[:2000])
        request_id = exc.headers.get("x-request-id") or exc.headers.get("x-groq-id")
        if request_id:
            print("Request ID:", request_id)
        return 1
    except (URLError, TimeoutError) as exc:
        print(f"ERROR: Could not reach Groq API: {exc}")
        return 1
    except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: Unexpected Groq response: {exc}")
        return 1

    if result.get("ok") is not True or not isinstance(result.get("message"), str):
        print("ERROR: Groq response did not match the expected JSON fields.")
        print(json.dumps(result, ensure_ascii=False))
        return 1

    print("SUCCESS: Groq API connection and strict JSON output are working.")
    print(f"Model: {model}")
    print(f"Message: {result['message']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
