import jieba

INTENT_KEYWORDS = {
    "flight": ["机票", "航班", "飞机"],
    "hotel": ["酒店", "住宿", "民宿", "宾馆"],
    "poi": ["景点", "门票", "游玩", "好玩", "攻略"],
}

COMBINED_KEYWORDS = ["旅游", "旅行", "出行", "度假", "游"]


def detect_intent(text):
    words = list(jieba.cut(text))
    for word in words:
        for intent, keywords in INTENT_KEYWORDS.items():
            if word in keywords:
                return intent, words
    for word in words:
        for kw in COMBINED_KEYWORDS:
            if kw in word:
                return "combined", words
    return "general", words


def is_followup(text, context):
    if not context:
        return False
    followup_signals = ["便宜", "贵", "近", "远", "换", "其他", "别的", "更", "再"]
    words = list(jieba.cut(text))
    for word in words:
        if word in followup_signals:
            return True
    return False


def rewrite_query(text, context):
    if not context:
        return text
    prev_query = context.get("query", "")
    prev_intent = context.get("intent", "general")
    return f"{prev_query} {text}"
