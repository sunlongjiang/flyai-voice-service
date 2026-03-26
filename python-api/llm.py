import json
import re
from openai import OpenAI

_client = OpenAI(
    base_url="http://172.16.4.242:20259/v1",
    api_key="EMPTY",
)
MODEL = "qwen3_235b_a22b"
TEMPERATURE = 0.7


def _strip_think(content):
    if not content:
        return ""
    return re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()


def chat(system_prompt, user_message, max_tokens=1024):
    try:
        resp = _client.chat.completions.create(
            model=MODEL,
            temperature=TEMPERATURE,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )
        return _strip_think(resp.choices[0].message.content)
    except Exception:
        return None


def chat_json(system_prompt, user_message, max_tokens=512):
    raw = chat(system_prompt, user_message, max_tokens)
    if not raw:
        return None
    try:
        if "```" in raw:
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
            if m:
                raw = m.group(1).strip()
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def chat_with_tools(messages, tools, max_tokens=1024):
    """Single-turn tool call: returns the assistant message (may contain tool_calls)."""
    try:
        resp = _client.chat.completions.create(
            model=MODEL,
            temperature=TEMPERATURE,
            max_tokens=max_tokens,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        return resp.choices[0].message
    except Exception:
        return None


# Tool definitions matching flyai CLI capabilities
FLYAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "fliggy_fast_search",
            "description": "综合极速搜索：用自然语言查询酒店、机票、景点、活动等旅行信息。适合模糊查询或综合性问题。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词，如'杭州三日游'、'北京亲子遛娃'"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "搜索酒店。可按目的地、入住退房日期、星级、价格等筛选。",
            "parameters": {
                "type": "object",
                "properties": {
                    "dest_name": {"type": "string", "description": "目的地(城市名)"},
                    "key_words": {"type": "string", "description": "关键词，如'亲子'、'海景'"},
                    "check_in_date": {"type": "string", "description": "入住日期 YYYY-MM-DD"},
                    "check_out_date": {"type": "string", "description": "退房日期 YYYY-MM-DD"},
                    "hotel_stars": {"type": "string", "description": "星级 1~5，逗号分隔"},
                    "max_price": {"type": "integer", "description": "最高价(元)"},
                    "sort": {"type": "string", "enum": ["distance_asc", "rate_desc", "price_asc", "price_desc"], "description": "排序方式"},
                },
                "required": ["dest_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_flight",
            "description": "搜索机票(国内/国际)。需要出发地和目的地。",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string", "description": "出发城市"},
                    "destination": {"type": "string", "description": "目的地城市"},
                    "dep_date": {"type": "string", "description": "出发日期 YYYY-MM-DD"},
                    "back_date": {"type": "string", "description": "回程日期 YYYY-MM-DD"},
                    "max_price": {"type": "integer", "description": "最高价"},
                    "sort_type": {"type": "string", "enum": ["1", "2", "3", "4", "5", "6", "7", "8"], "description": "排序: 3=价低→高 6=出发早→晚 8=直达优先"},
                },
                "required": ["origin", "destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_poi",
            "description": "搜索景点/活动。可按城市、类别、等级筛选。类别包括：自然风光、公园乐园、主题乐园、动物园、博物馆、古镇古村、温泉、露营等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_name": {"type": "string", "description": "城市名"},
                    "keyword": {"type": "string", "description": "景点名称关键词"},
                    "category": {"type": "string", "description": "景点类型，如：公园乐园、主题乐园、动物园、博物馆、自然风光、古镇古村、温泉、露营"},
                    "poi_level": {"type": "integer", "description": "景点等级 1-5 (对应1A-5A)"},
                },
                "required": ["city_name"],
            },
        },
    },
]


AGENT_SYSTEM_PROMPT = """你是一个智能旅行助手。用户会用自然语言提出旅行相关的问题。

你的工作流程：
1. 理解用户的意图，分解为需要查询的具体信息
2. 调用合适的搜索工具获取信息（可以调用多个工具）
3. 基于搜索结果，生成对用户友好的回复

关键规则：
- 对于综合性查询（如"北京遛娃"），你应该调用多个工具分别搜索不同类别
- 如果用户问机票，必须有出发地和目的地才能调 search_flight，否则用 fliggy_fast_search
- 今天的日期是 {today}
- "这周日"、"明天"等相对日期请转换为具体日期
- 可以并行调用多个工具，不需要一个一个调"""
