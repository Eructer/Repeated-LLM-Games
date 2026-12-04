from abc import abstractmethod, ABC
import importlib.util

AVAILABLE_ADAPTERS: list[str] = []


class LLMAdapter(ABC):
    @abstractmethod
    def call(self, text: str) -> str:
        """Calls an LLM with a text prompt and returns a response"""


if importlib.util.find_spec("openai") is not None: 
    from openai import OpenAI
    class OpenAIAdapter(LLMAdapter):
        """Adapter to allow queries with the OpenAI API"""
        def __init__(self, model: OpenAI, model_name: str, max_tokens: int = 4096, temperature: float = 1.0):
            self.model = model
            self.model_name = model_name
            self.max_tokens = max_tokens
            self.temperature = temperature
            super().__init__()

        def call(self, text):
            messages = [{"role": "user", "content": text}]

            use_new_api = self.model_name.startswith(("gpt-5", "o1", "o3"))
            if use_new_api:
                # Newer models use max completion tokens
                response = self.model_name.chat.completions.create(
                    model=self.model_name,
                    max_completion_tokens=self.max_tokens,
                    messages=messages,
                )
            else:
                response = self.model.chat.completions.create(
                    model=self.model_name,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    messages=messages,
                )
            return response.choices[0].message.content.strip()

    AVAILABLE_ADAPTERS.append("openai")

if importlib.util.find_spec("google") and importlib.util.find_spec("google.genai") is not None: 
    from google import genai

    class GoogleAdapter(LLMAdapter):
        def __init__(self, client: genai.Client, model_name: str):
            self.client = client
            self.model_name = model_name
            super().__init__()

        def call(self, text: str) -> str:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents={'text': text}
            )

            return response.text

    AVAILABLE_ADAPTERS.append("google")

if importlib.util.find_spec("anthropic") is not None:
    import anthropic

    class AnthropicAdapter(LLMAdapter):
        def __init__(self, client: anthropic.Anthropic, model_name: str):
            self.client = client
            self.model_name = model_name
            super().__init__()

        def call(self, text: str) -> str:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=4096,
                messages=[
                    {"role": "user", "content": text}
                ]
            )

            return response.content[0].text

    AVAILABLE_ADAPTERS.append("anthropic")

if importlib.util.find_spec("ollama"):
    import ollama
    
    class OllamaAdapter(LLMAdapter):
        def __init__(self, client: ollama.Client, model_name: str, type: "local" or "remote" = "local"):
            self.type = type
            self.client = client
            self.model_name = model_name
            super().__init__()

        def call(self, text: str) -> str:
            response = self.client.chat(
                model=self.model_name,
                messages=[{"role" : "user", "content" : text}],
                think = False,
                options = {"num_ctx" : 4096}
            )

            return response["message"]["content"]

        def unload(self):
            self.client.chat(model=self.model_name, messages=[], keep_alive = 0)
    
    AVAILABLE_ADAPTERS.append("ollama")



if __name__ == "__main__":
    print("List of supported ADAPTERS according to library configuration")
    print(AVAILABLE_ADAPTERS)