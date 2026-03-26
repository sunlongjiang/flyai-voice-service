import json
from llm import chat

SUMMARIZE_SYSTEM_PROMPT = """你是一个语音助手的回复生成器。根据旅行搜索结果，生成简洁自然的中文口语回复。
要求：
- 用口语化的中文，适合语音播报（TTS）
- 简洁，不超过3句话
- 提及关键信息：数量、价格范围、推荐亮点
- 如果没有结果，友好地告知用户
- 不要使用markdown格式，纯文本即可"""


def summarize_results(intent, results):
    if not results or not results.get("success"):
        error_msg = results.get("message", "") if results else ""
        return f"抱歉，查询暂时没有结果。{error_msg}"

    data = results.get("data", {})
    if not data:
        return "查询完成，但没有找到匹配的结果，您可以换个关键词试试。"

    # Try LLM summary
    data_summary = _extract_data_summary(intent, data)
    if data_summary:
        llm_result = chat(
            SUMMARIZE_SYSTEM_PROMPT,
            f"查询类型: {intent}\n搜索结果摘要:\n{data_summary}",
            max_tokens=200,
        )
        if llm_result:
            return llm_result

    # Fallback to template
    return _template_summary(intent, data)


def _extract_data_summary(intent, data):
    try:
        items = _extract_items(data)
        if not items:
            if isinstance(data, dict) and intent == "combined":
                parts = []
                for key in ("flight", "hotel", "poi"):
                    sub = data.get(key, {})
                    if sub and sub.get("success"):
                        sub_items = _extract_items(sub.get("data", {}))
                        parts.append(f"{key}: {len(sub_items)}条结果")
                return f"组合搜索结果: {', '.join(parts)}" if parts else None
            return None

        preview = json.dumps(items[:3], ensure_ascii=False, default=str)
        if len(preview) > 1500:
            preview = preview[:1500] + "..."
        return f"共{len(items)}条结果，前3条:\n{preview}"
    except Exception:
        return json.dumps(data, ensure_ascii=False, default=str)[:500]


def _extract_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("itemList", "items", "flights", "hotels", "pois", "data"):
            val = data.get(key)
            if val is not None:
                return _extract_items(val)
    return []


def _template_summary(intent, data):
    items = _extract_items(data)
    count = len(items) if items else 0
    label = {"flight": "航班", "hotel": "酒店", "poi": "景点", "combined": "旅行信息"}.get(intent, "结果")
    if count:
        return f"为您找到 {count} 条{label}信息。"
    return "为您找到了相关旅行信息。"
