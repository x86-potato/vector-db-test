import os
import requests
import config as config

class LLMClient:

    def __init__(self, endpoint: str = None):
        self.endpoint = endpoint or os.environ.get("LLM_API_URL", config.LLM_API_URL)

    def prompt(self, text: str, max_tokens: int = 256, chat: bool = True, **kwargs) -> str:
        if chat:
            payload = {
                "model": "local-llm",
                "messages": [{"role": "user", "content": text}],
                "max_tokens": max_tokens,
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 1.0),
            }
        else:
            payload = {
                "model": "local-llm",
                "prompt": text,
                "max_tokens": max_tokens,
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 1.0),
            }

        payload.update(kwargs)

        try:
            endpoint = f"{self.endpoint}/v1/chat/completions" if chat else f"{self.endpoint}/v1/completions"
            response = requests.post(endpoint, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            choices = data.get("choices", [])

            if not choices:
                return ""

            if chat:
                return choices[0].get("message", {}).get("content", "")
            else:
                return choices[0].get("text", "")
        except requests.RequestException as e:
            print(f"[LLMClient] Request failed: {e}")
            return ""


if __name__ == "__main__":
    client = LLMClient()
    result = client.prompt("Write a short poem about AI")
    print(result)
