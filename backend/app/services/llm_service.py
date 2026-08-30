"""LLM 调用封装（OpenAI 兼容接口），支持超时重试与 JSON 输出。"""
import json
from typing import Any

from openai import AsyncOpenAI

from app.config.settings import get_settings
from app.utils import logger

settings = get_settings()
log = logger.get_logger(__name__)

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY or "sk-placeholder",
            base_url=settings.OPENAI_BASE_URL,
            timeout=settings.LLM_TIMEOUT,
        )
    return _client


async def chat(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float | None = None,
    max_retries: int = 3,
) -> str | None:
    """普通对话，失败重试指数退避，最终失败返回 None。"""
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    delay = 1
    for attempt in range(max_retries):
        try:
            resp = await get_client().chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=temperature if temperature is not None else settings.LLM_TEMPERATURE,
            )
            return resp.choices[0].message.content
        except Exception as e:
            log.warning(f"LLM 调用失败(第{attempt + 1}次): {e}")
            if attempt == max_retries - 1:
                return None
            import asyncio
            await asyncio.sleep(delay)
            delay *= 2
    return None


async def chat_with_json(prompt: str, system_prompt: str | None = None) -> dict | None:
    """强制 JSON 输出：要求 LLM 只输出 JSON，并尝试解析。"""
    text = await chat(
        prompt,
        system_prompt=(system_prompt or "") + "\n必须只输出一个合法的 JSON 对象，不要输出任何其他文字。",
        temperature=0.1,
    )
    if not text:
        return None
    # 去掉可能的 markdown 代码块围栏
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = [ln for ln in lines if not ln.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # 兜底：截取第一个 { 到最后一个 }
        try:
            start = cleaned.index("{")
            end = cleaned.rindex("}") + 1
            return json.loads(cleaned[start:end])
        except Exception:
            log.error(f"JSON 解析失败，原文: {cleaned[:200]}")
            return None


async def stream_chat(prompt: str, system_prompt: str | None = None):
    """流式对话，返回 async generator of text chunks。"""
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    try:
        stream = await get_client().chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta
    except Exception as e:
        log.error(f"流式调用失败: {e}")
        yield None
