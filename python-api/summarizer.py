def summarize_results(intent, results):
    if not results or not results.get("success"):
        return "未找到相关结果，请换个关键词试试。"

    data = results.get("data", {})
    if not data:
        return "查询完成，但没有找到匹配的结果。"

    if intent == "flight":
        return _summarize_flight(data)
    elif intent == "hotel":
        return _summarize_hotel(data)
    elif intent == "poi":
        return _summarize_poi(data)
    elif intent == "combined":
        return _summarize_combined(data)
    else:
        return _summarize_general(data)


def _summarize_flight(data):
    items = data if isinstance(data, list) else data.get("items", data.get("flights", []))
    if not items:
        return "未找到相关航班信息。"
    count = len(items) if isinstance(items, list) else 1
    return f"为您找到 {count} 条航班信息。"


def _summarize_hotel(data):
    items = data if isinstance(data, list) else data.get("items", data.get("hotels", []))
    if not items:
        return "未找到相关酒店信息。"
    count = len(items) if isinstance(items, list) else 1
    return f"为您找到 {count} 家酒店。"


def _summarize_poi(data):
    items = data if isinstance(data, list) else data.get("items", data.get("pois", []))
    if not items:
        return "未找到相关景点信息。"
    count = len(items) if isinstance(items, list) else 1
    return f"为您找到 {count} 个景点或活动。"


def _summarize_combined(data):
    parts = []
    if isinstance(data, dict):
        for key, label in [("flight", "航班"), ("hotel", "酒店"), ("poi", "景点")]:
            sub = data.get(key, {})
            if sub and sub.get("success"):
                sub_data = sub.get("data", {})
                items = sub_data if isinstance(sub_data, list) else sub_data.get("items", [])
                if items:
                    parts.append(f"{len(items)} 条{label}信息")
        if parts:
            return f"为您找到 {'、'.join(parts)}。"
    return "为您查询了多个类型的旅行信息。"


def _summarize_general(data):
    if isinstance(data, list):
        return f"为您找到 {len(data)} 条相关结果。"
    return "为您找到了相关旅行信息。"
