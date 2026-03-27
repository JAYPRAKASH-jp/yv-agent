import requests
import logging

from config.settings import (
    LLM_BACKEND,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OPENROUTER_BASE_URL,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
)

logger = logging.getLogger(__name__)


class LLMClient:

    def __init__(self, backend=None):
        self.backend = backend or LLM_BACKEND
        self._validate()

    def _validate(self):
        if self.backend == "openrouter" and not OPENROUTER_API_KEY:
            raise ValueError(
                "OPENROUTER_API_KEY is not set. "
                "Set it in the .env file."
            )

        if self.backend not in ("ollama", "openrouter"):
            raise ValueError(
                f"Unknown LLM backend: '{self.backend}'. "
                f"Use 'ollama' or 'openrouter'."
            )

        logger.info(
            "LLM client ready | backend=%s | model=%s",
            self.backend,
            OPENROUTER_MODEL if self.backend == "openrouter" else OLLAMA_MODEL,
        )

    def generate(self, prompt, temperature=0.7, max_tokens=2000):
        if self.backend == "ollama":
            return self._call_ollama(prompt, temperature, max_tokens)
        return self._call_openrouter(prompt, temperature, max_tokens)

    def _call_ollama(self, prompt, temperature, max_tokens):
        url = f"{OLLAMA_BASE_URL}/api/chat"
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful assistant that responds "
                        "only in valid JSON format."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
            "format": "json",
        }

        logger.info("Sending request to Ollama | model=%s", OLLAMA_MODEL)

        try:
            response = requests.post(url, json=payload, timeout=600)
            response.raise_for_status()
            result = response.json()
            content = result["message"]["content"]

            logger.info(
                "Ollama response received | chars=%d", len(content)
            )
            return content

        except requests.ConnectionError:
            logger.error("Cannot connect to Ollama at %s", OLLAMA_BASE_URL)
            raise ConnectionError(
                f"Cannot connect to Ollama at {OLLAMA_BASE_URL}. "
                f"Run: ollama serve"
            )
        except requests.Timeout:
            logger.error("Ollama request timed out")
            raise TimeoutError(
                "Ollama request timed out. The model may still be loading."
            )
        except Exception as exc:
            logger.error("Ollama call failed | error=%s", exc)
            raise

    def _call_openrouter(self, prompt, temperature, max_tokens):
        url = f"{OPENROUTER_BASE_URL}/chat/completions"

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/english-channel-agent",
            "X-Title": "English Channel Agent",
        }

        payload = {
            "model": OPENROUTER_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful assistant that responds "
                        "only in valid JSON format."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }

        logger.info(
            "Sending request to OpenRouter | model=%s", OPENROUTER_MODEL
        )

        try:
            response = requests.post(
                url, headers=headers, json=payload, timeout=60
            )
            response.raise_for_status()
            result = response.json()
            content = result["choices"][0]["message"]["content"]

            logger.info(
                "OpenRouter response received | model=%s | chars=%d",
                OPENROUTER_MODEL,
                len(content),
            )
            return content

        except requests.HTTPError as exc:
            logger.error(
                "OpenRouter HTTP error | status=%s | body=%s",
                exc.response.status_code,
                exc.response.text[:300],
            )
            raise
        except Exception as exc:
            logger.error("OpenRouter call failed | error=%s", exc)
            raise

    def health_check(self):
        try:
            if self.backend == "ollama":
                resp = requests.get(
                    f"{OLLAMA_BASE_URL}/api/tags", timeout=5
                )
                healthy = resp.status_code == 200
            else:
                resp = requests.get(
                    f"{OPENROUTER_BASE_URL}/models",
                    headers={
                        "Authorization": f"Bearer {OPENROUTER_API_KEY}"
                    },
                    timeout=5,
                )
                healthy = resp.status_code == 200

            if healthy:
                logger.info("Health check passed | backend=%s", self.backend)
            else:
                logger.warning(
                    "Health check failed | backend=%s | status=%s",
                    self.backend,
                    resp.status_code,
                )
            return healthy

        except Exception as exc:
            logger.error(
                "Health check error | backend=%s | error=%s",
                self.backend,
                exc,
            )
            return False