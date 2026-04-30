from openai import OpenAI

from app.config import settings


class LLMService:
    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def generate(self, system_prompt: str, history: list[dict], user_message: str) -> str:
        if not self.client:
            return (
                "Демо-режим без OpenAI API ключа. Добавьте OPENAI_API_KEY в .env, "
                "чтобы получить полноценные ответы модели."
            )

        messages = [{"role": "system", "content": system_prompt}] + history + [
            {"role": "user", "content": user_message}
        ]
        resp = self.client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=messages,
            temperature=0.4,
        )
        return resp.choices[0].message.content or "Не удалось сгенерировать ответ."


llm_service = LLMService()
