import json
import urllib.request
import urllib.error
from typing import List, Dict, Any
from ai.providers.base import BaseAIProvider
from utils.logger import logger


class OllamaProvider(BaseAIProvider):
    def __init__(self, model_name: str = "qwen2.5:1.5b", api_base: str = "http://localhost:11434", **kwargs):
        super().__init__(api_key="", model_name=model_name, **kwargs)
        self.api_base = api_base.rstrip("/")
        self.endpoint = self._build_endpoint(self.api_base)
        self._available = None

    @staticmethod
    def _build_endpoint(api_base: str) -> str:
        if api_base.endswith("/v1/chat/completions"):
            return api_base
        if api_base.endswith("/v1"):
            return f"{api_base}/chat/completions"
        return f"{api_base}/v1/chat/completions"

    def _send_request(self, data: Dict[str, Any], timeout: int = 120) -> Dict[str, Any]:
        logger.debug(f"Ollama Request Endpoint: {self.endpoint}")
        # Only log the shape of messages to avoid flooding logs with full history
        log_data = data.copy()
        if "messages" in log_data:
            log_data["messages"] = f"[{len(log_data['messages'])} messages]"
        logger.info(f"Ollama Request Payload: {log_data}")
        
        payload = json.dumps(data).encode("utf-8")
        request = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status_code = response.getcode()
                logger.info(f"Ollama Response Status Code: {status_code}")
                body = response.read()
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            logger.error(f"HTTPError {e.code}: {e.read().decode('utf-8')}")
            raise
        except Exception as e:
            logger.exception("Failed to send request to Ollama:")
            raise

    def is_available(self) -> bool:
        if self._available is not None:
            return self._available

        try:
            logger.info(f"Pinging Ollama at {self.api_base}/api/tags to verify model: {self.model_name}")
            req = urllib.request.Request(f"{self.api_base}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.getcode() == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    models = [m["name"] for m in data.get("models", [])]
                    
                    if self.model_name in models:
                        logger.info(f"Startup Self-Test: Model '{self.model_name}' verified successfully.")
                        self._available = True
                    else:
                        # Sometimes Ollama models drop the :latest tag in the output if specified
                        if f"{self.model_name}:latest" in models or self.model_name.replace(":latest", "") in models:
                            logger.info(f"Startup Self-Test: Model '{self.model_name}' verified successfully (alias match).")
                            self._available = True
                        else:
                            logger.error(f"Startup Self-Test Failed: Model '{self.model_name}' not found. Installed models: {models}")
                            self._available = False
                else:
                    logger.error(f"Ollama API tags request failed with status: {response.getcode()}")
                    self._available = False
        except Exception as e:
            logger.error(f"Ollama availability check failed: {e}")
            self._available = False
            
        return self._available

    def generate_response(self, prompt: str, system_prompt: str, history: List[Dict[str, str]]) -> str:
        if not self.is_available():
            return (
                "Error: Ollama is not available at the configured API base, or the selected model is not installed. "
                "Please verify your settings and run `ollama pull [model_name]`."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": prompt})

        try:
            logger.info(f"Generating response using model: {self.model_name}")
            response = self._send_request({
                "model": self.model_name,
                "messages": messages,
                "temperature": 0.7,
                "stream": False
            })
            choices = response.get("choices", [])
            if choices:
                choice = choices[0]
                if isinstance(choice, dict):
                    if "message" in choice and isinstance(choice["message"], dict):
                        return choice["message"].get("content", "") or ""
                    return choice.get("content", "") or ""
            return ""
        except Exception as e:
            logger.exception(f"Ollama API Error Traceback:")
            return f"Sorry, I encountered an error while reaching my brain (Ollama): {str(e)}"
