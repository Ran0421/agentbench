"""Minimal client for any OpenAI-compatible chat API with tool calling."""
import json
import os
import time
import urllib.error
import urllib.request


class APIError(Exception):
    pass


class ToolUseError(APIError):
    """The model produced a tool call the provider rejected. A model failure."""

    def __init__(self, message, generation):
        super().__init__(message)
        self.generation = generation


class LLM:
    def __init__(self):
        self.key = os.environ["LLM_API_KEY"]
        self.model = os.environ["LLM_MODEL"]
        self.base = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")

    def chat(self, messages, tools, retries=8):
        body = json.dumps({"model": self.model, "messages": messages,
                           "tools": tools, "temperature": 0.2}).encode()
        last = "none"
        for attempt in range(retries):
            request = urllib.request.Request(
                f"{self.base}/chat/completions", data=body,
                headers={"Authorization": f"Bearer {self.key}",
                         "Content-Type": "application/json",
                         "User-Agent": "agentbench/0.1"})
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    data = json.load(response)
                return data["choices"][0]["message"], data.get("usage", {})
            except urllib.error.HTTPError as error:
                detail = error.read().decode(errors="replace")
                if error.code == 400 and "tool_use_failed" in detail:
                    try:
                        info = json.loads(detail)["error"]
                    except (json.JSONDecodeError, KeyError):
                        info = {}
                    raise ToolUseError(info.get("message", detail[:300]),
                                       info.get("failed_generation", ""))
                if error.code != 429 and error.code < 500:
                    raise APIError(f"{error.code}: {detail[:300]}")
                last = f"{error.code}: {detail[:300]}"
                wait = float(error.headers.get("retry-after") or 2 ** attempt) + 1
                if wait > 180:
                    raise APIError(f"quota exhausted, retry in {wait:.0f}s. {last}")
            except (urllib.error.URLError, TimeoutError) as error:
                last = str(error)
                wait = 2 ** attempt
            wait = min(wait, 180)
            print(f"  waiting {wait:.0f}s after {last[:200]}", flush=True)
            time.sleep(wait)
        raise APIError(f"retries exhausted; last error: {last}")
