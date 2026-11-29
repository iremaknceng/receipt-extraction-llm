from __future__ import annotations

from typing import Optional

from dotenv import load_dotenv


def get_client():
    load_dotenv()
    from app.vlm_pipeline.pipeline import get_gemini_client

    return get_gemini_client()


def get_model() -> str:
    load_dotenv()
    from app.vlm_pipeline.pipeline import DEFAULT_MODELS, get_provider
    from app.vlm_pipeline.pipeline import get_model as get_vlm_model

    if get_provider() == "gemini":
        return get_vlm_model("gemini")
    return DEFAULT_MODELS["gemini"]


def generate(prompt: str, model: str) -> tuple[str, int, int]:
    from google.genai import types

    response = get_client().models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0),
    )
    usage = getattr(response, "usage_metadata", None)
    input_tokens = (usage.prompt_token_count or 0) if usage else 0
    output_tokens = 0
    if usage:
        output_tokens = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return response.text or "", input_tokens, output_tokens


class GeminiLLM:
    def __init__(self, model: Optional[str] = None):
        self.model = model or get_model()
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def __call__(self, prompt: str) -> str:
        self.calls += 1
        text, input_tokens, output_tokens = generate(prompt, self.model)
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        return text


def call_llm(prompt: str) -> str:
    return generate(prompt, get_model())[0]
