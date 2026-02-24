import json
import re
import urllib.error
import urllib.request
from typing import Dict, List, Tuple

from config import Settings
from models import LLMInput, LLMResult, SessionMessage, TokenUsage


def _extract_json_object(text: str) -> Dict:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return json.loads(text)
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        raise ValueError("LLM output did not contain a JSON object.")
    return json.loads(match.group(0))


def _messages_payload(
    system_prompt: str,
    session_messages: List[SessionMessage],
    user_message: str,
    sql_hint: str = "",
) -> List[Dict[str, str]]:
    msgs: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for m in session_messages:
        msgs.append({"role": m.role, "content": m.content})
    hint_text = f"\nSuggested SQL seed:\n{sql_hint}" if sql_hint else ""
    msgs.append(
        {
            "role": "user",
            "content": (
                "Return ONLY valid JSON with keys natural_language_answer and sql_query.\n"
                f"Question: {user_message}{hint_text}"
            ),
        }
    )
    return msgs


def _call_openai_chat(settings: Settings, payload: Dict) -> Dict:
    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    return _http_post_json(
        url=url,
        payload=payload,
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
    )


def _call_openai_responses(settings: Settings, messages: List[Dict[str, str]]) -> Dict:
    url = f"{settings.openai_base_url.rstrip('/')}/responses"
    resp_input: List[Dict] = []
    for msg in messages:
        role = str(msg["role"]).strip().lower()
        content_type = "input_text" if role in ("user", "system", "developer") else "output_text"
        resp_input.append(
            {
                "role": role,
                "content": [{"type": content_type, "text": msg["content"]}],
            }
        )
    payload: Dict = {
        "model": settings.model_name,
        "input": resp_input,
        "max_output_tokens": settings.max_tokens,
        "text": {"format": {"type": "json_object"}},
    }
    if settings.temperature > 0:
        payload["temperature"] = settings.temperature
    return _http_post_json(
        url=url,
        payload=payload,
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
    )


def _call_azure_chat(settings: Settings, payload: Dict) -> Dict:
    if not settings.azure_endpoint or not settings.azure_deployment:
        raise ValueError("Azure endpoint/deployment is missing.")
    url = (
        f"{settings.azure_endpoint}/openai/deployments/{settings.azure_deployment}"
        f"/chat/completions?api-version={settings.azure_api_version}"
    )
    return _http_post_json(
        url=url,
        payload=payload,
        headers={
            "api-key": settings.azure_api_key,
            "Content-Type": "application/json",
        },
    )


def _http_post_json(url: str, payload: Dict, headers: Dict[str, str]) -> Dict:
    req = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        body = ""
        try:
            body = ex.read().decode("utf-8", errors="replace")
        except Exception:
            body = str(ex)
        raise RuntimeError(f"HTTP {ex.code} from provider: {body}") from ex


def _extract_result(raw: Dict, fallback_model: str) -> Tuple[str, str, TokenUsage, str]:
    choices = raw.get("choices") or []
    if not choices:
        raise ValueError("LLM response contained no choices.")
    content = choices[0].get("message", {}).get("content", "")
    parsed = _extract_json_object(content)
    answer = str(parsed.get("natural_language_answer", "")).strip()
    sql_query = str(parsed.get("sql_query", "")).strip()
    usage = raw.get("usage") or {}
    token_usage = TokenUsage(
        prompt_tokens=int(usage.get("prompt_tokens", 0)),
        completion_tokens=int(usage.get("completion_tokens", 0)),
        total_tokens=int(usage.get("total_tokens", 0)),
    )
    model = str(raw.get("model", fallback_model))
    return answer, sql_query, token_usage, model


def _extract_result_from_responses(raw: Dict, fallback_model: str) -> Tuple[str, str, TokenUsage, str]:
    text = str(raw.get("output_text", "")).strip()
    if not text:
        output = raw.get("output") or []
        parts: List[str] = []
        for item in output:
            for content in item.get("content", []):
                if content.get("type") in ("output_text", "text"):
                    maybe = content.get("text")
                    if isinstance(maybe, str):
                        parts.append(maybe)
                    elif isinstance(maybe, dict):
                        parts.append(str(maybe.get("value", "")))
        text = "\n".join(p for p in parts if p).strip()
    if not text:
        raise ValueError("Responses API returned no output text.")

    parsed = _extract_json_object(text)
    answer = str(parsed.get("natural_language_answer", "")).strip()
    sql_query = str(parsed.get("sql_query", "")).strip()

    usage = raw.get("usage") or {}
    prompt_tokens = int(usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0)
    completion_tokens = int(usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0)
    total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens) or 0)
    token_usage = TokenUsage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
    )
    model = str(raw.get("model", fallback_model))
    return answer, sql_query, token_usage, model


def generate_answer(settings: Settings, llm_input: LLMInput) -> LLMResult:
    messages = _messages_payload(
        system_prompt=settings.system_prompt,
        session_messages=llm_input.session_messages,
        user_message=llm_input.user_message,
        sql_hint=llm_input.sql_hint or "",
    )

    if settings.provider == "openai":
        # Newer OpenAI models (including gpt-5-mini) are most reliable on /responses.
        raw = _call_openai_responses(settings, messages)
        result_extractor = _extract_result_from_responses
    elif settings.provider == "azure":
        payload = {
            "messages": messages,
            "temperature": settings.temperature,
            "max_tokens": settings.max_tokens,
        }
        payload.pop("model", None)
        raw = _call_azure_chat(settings, payload)
        result_extractor = _extract_result
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER '{settings.provider}'. Use 'openai' or 'azure'.")

    try:
        answer, sql_query, token_usage, model = result_extractor(raw, settings.model_name)
    except (ValueError, KeyError, json.JSONDecodeError):
        answer = "I could not parse model output into the required schema."
        sql_query = llm_input.sql_hint or "SELECT 1;"
        token_usage = TokenUsage()
        model = settings.model_name

    return LLMResult(
        natural_language_answer=answer,
        sql_query=sql_query,
        token_usage=token_usage,
        model=model,
        raw=raw,
    )

