import jieba
from llm import chat_json

INTENT_KEYWORDS = {
    "flight": ["机票", "航班", "飞机"],
    "hotel": ["酒店", "住宿", "民宿", "宾馆"],
    "poi": ["景点", "门票", "游玩", "好玩", "攻略"],
}
COMBINED_KEYWORDS = ["旅游", "旅行", "出行", "度假", "游"]

INTENT_SYSTEM_PROMPT = """你是一个旅行查询意图识别助手。用户会输入旅行相关的自然语言查询。
你需要返回一个JSON对象，包含以下字段：
- intent: 意图类型，只能是 "flight"(机票)、"hotel"(酒店)、"poi"(景点)、"combined"(综合旅行)、"general"(其他) 之一
- params: 提取的参数对象，可能包含：
  - origin: 出发城市
  - destination: 目的地城市
  - date: 日期 (YYYY-MM-DD格式)
  - checkin: 入住日期
  - checkout: 退房日期
  - keywords: 关键词
- is_followup: 布尔值，是否是追问（如"便宜点的""换个时间"）
- rewritten_query: 如果是追问，结合上下文重写后的完整查询；否则为null

只返回JSON，不要解释。"""


def detect_intent(text, context=None):
    context_str = ""
    if context:
        context_str = f"\n上一轮查询: {context.get('query', '')}\n上一轮意图: {context.get('intent', '')}"

    user_msg = f"用户输入: {text}{context_str}"
    result = chat_json(INTENT_SYSTEM_PROMPT, user_msg, max_tokens=256)

    if result and isinstance(result, dict):
        intent = result.get("intent", "general")
        if intent not in ("flight", "hotel", "poi", "combined", "general"):
            intent = "general"
        params = result.get("params", {})
        is_followup = result.get("is_followup", False)
        rewritten = result.get("rewritten_query")
        return intent, params, is_followup, rewritten

    # Fallback to keyword matching
    return _keyword_fallback(text)


def _keyword_fallback(text):
    words = list(jieba.cut(text))
    for word in words:
        for intent, keywords in INTENT_KEYWORDS.items():
            if word in keywords:
                return intent, {"keywords": text}, False, None
    for word in words:
        for kw in COMBINED_KEYWORDS:
            if kw in word:
                return "combined", {"keywords": text}, False, None
    return "general", {"keywords": text}, False, None
