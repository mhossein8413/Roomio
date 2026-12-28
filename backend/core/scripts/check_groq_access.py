import os
import json
import urllib.request
import urllib.error

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "core.settings"
)

import django
django.setup()

from django.conf import settings


def test_groq():
    api_key = settings.GROQ_API_KEY

    if not api_key:
        print("ERROR: GROQ_API_KEY is empty")
        return

    url = "https://api.groq.com/openai/v1/models"

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "RoomioBackend/1.0",
        },
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:
            data = json.loads(
                response.read().decode("utf-8")
            )

            print("HTTP STATUS:", response.status)
            print("GROQ CONNECTION: SUCCESS")

            models = [
                item["id"]
                for item in data.get("data", [])
            ]

            target = "openai/gpt-oss-120b"

            print("TARGET MODEL AVAILABLE:", target in models)

    except urllib.error.HTTPError as exc:
        body = exc.read().decode(
            "utf-8",
            errors="replace"
        )

        print("HTTP STATUS:", exc.code)
        print("ERROR BODY:", body[:1500])
        print("CF-RAY:", exc.headers.get("cf-ray"))
        print("SERVER:", exc.headers.get("server"))

    except Exception as exc:
        print("CONNECTION ERROR:", str(exc))


if __name__ == "__main__":
    test_groq()