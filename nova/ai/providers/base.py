from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseAIProvider(ABC):
    def __init__(self, api_key: str, model_name: str, **kwargs):
        self.api_key = api_key
        self.model_name = model_name
        self.settings = kwargs

    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: str, history: List[Dict[str, str]]) -> str:
        """
        Generates a text response from the LLM.
        
        Args:
            prompt: The current user message/prompt.
            system_prompt: System prompt instructing the assistant's personality and instructions.
            history: List of dictionary messages like [{'role': 'user'|'assistant', 'content': '...'}]
            
        Returns:
            The text response from the model.
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Returns True if the provider is fully configured and ready."""
        pass
