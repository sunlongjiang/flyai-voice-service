import asyncio
import json
import time
from datetime import date

from llm import chat_with_tools, FLYAI_TOOLS, AGENT_SYSTEM_PROMPT, _strip_think
from client import call_node_service


TOOL_TO_ENDPOINT = {
    "fliggy_fast_search": ("/api/search", lambda p: {"query": p["query"]}),
    "search_hotels": ("/api/hotel", lambda p: {
        "query": p.get("dest_name", ""),
        "checkin": p.get("check_in_date"),
        "checkout": p.get("check_out_date"),
    }),
    "search_flight": ("/api/flight", lambda p: {
        "query": f"{p.get('origin', '')}到{p.get('destination', '')}的机票",
        "origin": p.get("origin"),
        "destination": p.get("destination"),
        "date": p.get("dep_date"),
    }),
    "search_poi": ("/api/poi", lambda p: {
        "query": p.get("keyword", p.get("city_name", "")),
        "city": p.get("city_name"),
        "category": p.get("category"),
    }),
}


async def run_agent(user_text, session_context=None, request_id=""):
    """Run the LLM agent: plan tools → execute in parallel → template format."""
    today_str = date.today().isoformat()
    system_prompt = AGENT_SYSTEM_PROMPT.format(today=today_str)

    messages = [{"role": "system", "content": system_prompt}]

    if session_context:
        prev = session_context.get("query", "")
        if prev:
            messages.append({"role": "user", "content": prev})
            prev_summary = session_context.get("summary", "")
            if prev_summary:
                messages.append({"role": "assistant", "content": prev_summary[:200]})

    messages.append({"role": "user", "content": user_text})

    # Step 1: LLM plans tools (single LLM call, low max_tokens for speed)
    t0 = time.time()
    assistant_msg = chat_with_tools(messages, FLYAI_TOOLS, max_tokens=512)
    plan_ms = int((time.time() - t0) * 1000)

    if not assistant_msg:
        return _fallback_result(user_text, plan_ms)

    if not assistant_msg.tool_calls:
        content = _strip_think(assistant_msg.content or "")
        return {
            "success": True,
            "summary": content or "我没有找到相关的旅行信息，请换个方式描述试试。",
            "tool_calls": [],
            "data": {},
            "timing": {"plan_ms": plan_ms, "search_ms": 0, "total_ms": plan_ms},
        }

    # Step 2: Execute all tool calls in parallel
    t1 = time.time()
    tool_calls = assistant_msg.tool_calls
    tool_results = await _execute_tools(tool_calls, request_id)
    search_ms = int((time.time() - t1) * 1000)

    # Step 3: Template-based formatting (NO second LLM call)
    tool_call_info = []
    all_items = []
    for tc, result in zip(tool_calls, tool_results):
        args = _parse_args(tc.function.arguments)
        success = result.get("success", False)
        tool_call_info.append({
            "tool": tc.function.name,
            "args": args,
            "success": success,
            "duration": result.get("duration"),
        })
        if success:
            items = _extract_items(result.get("data", {}))
            category = args.get("category", args.get("keyword", tc.function.name))
            for item in items:
                enriched = {**item, "_source_tool": tc.function.name, "_category": category}
                all_items.append(enriched)

    summary = _format_rich_summary(user_text, all_items, tool_call_info)
    total_ms = int((time.time() - t0) * 1000)

    return {
        "success": len(all_items) > 0,
        "summary": summary,
        "tool_calls": tool_call_info,
        "data": {f"{tc.function.name}_{i}": r for i, (tc, r) in enumerate(zip(tool_calls, tool_results))},
        "timing": {"plan_ms": plan_ms, "search_ms": search_ms, "total_ms": total_ms},
    }


def _format_rich_summary(query, items, tool_info):
    """Template-based rich summary — no LLM needed, instant."""
    if not items:
        tools_tried = ", ".join(t["tool"] for t in tool_info)
        return f"抱歉，关于「{query}」暂时没有找到匹配的结果。（已搜索: {tools_tried}）"

    # Group by category
    groups = {}
    for item in items:
        cat = item.get("_category", "其他")
        if cat not in groups:
            groups[cat] = []
        groups[cat].append(item)

    lines = [f"为您搜索「{query}」，共找到 {len(items)} 条结果：\n"]

    for idx, (cat, cat_items) in enumerate(groups.items(), 1):
        lines.append(f"### {_category_emoji(cat)} {cat}（{len(cat_items)}条）\n")
        for i, item in enumerate(cat_items[:5], 1):
            name = _get_name(item)
            if not name:
                continue
            address = item.get("address", "")
            star = item.get("star", "")
            detail_url = item.get("detailUrl") or (item.get("info", {}) or {}).get("jumpUrl", "")
            pic_url = item.get("mainPic") or (item.get("info", {}) or {}).get("picUrl", "")
            price = item.get("price") or (item.get("info", {}) or {}).get("price", "")

            line = f"{i}. **{name}**"
            if star:
                line += f"（{star}）"
            if address:
                line += f"\n   📍 {address}"
            if price:
                line += f"\n   💰 {price}"
            if detail_url:
                line += f"\n   🔗 [查看详情]({detail_url})"
            lines.append(line + "\n")

        if len(cat_items) > 5:
            lines.append(f"   ...还有 {len(cat_items) - 5} 条结果\n")

    # Timing info
    search_tools = [t for t in tool_info if t["success"]]
    timing = f"共调用 {len(tool_info)} 个搜索（{len(search_tools)} 个成功）"
    lines.append(f"\n---\n{timing}")

    return "\n".join(lines)


def _category_emoji(cat):
    emojis = {
        "公园乐园": "🌳", "主题乐园": "🎡", "动物园": "🐘",
        "博物馆": "🏛️", "自然风光": "🏔️", "古镇古村": "🏘️",
        "温泉": "♨️", "露营": "⛺", "search_hotels": "🏨",
        "search_flight": "✈️", "fliggy_fast_search": "🔍",
    }
    for key, emoji in emojis.items():
        if key in cat:
            return emoji
    return "📌"


def _get_name(item):
    if isinstance(item, dict):
        return item.get("name") or item.get("title") or (item.get("info", {}) or {}).get("title", "")
    return ""


async def _execute_tools(tool_calls, request_id):
    tasks = []
    for tc in tool_calls:
        name = tc.function.name
        args = _parse_args(tc.function.arguments)
        endpoint_info = TOOL_TO_ENDPOINT.get(name)
        if endpoint_info:
            endpoint, param_fn = endpoint_info
            body = param_fn(args)
            if name == "search_poi" and args.get("category"):
                body["category"] = args["category"]
            tasks.append(call_node_service(endpoint, body, request_id))
        else:
            async def _make_err(tool_name=name):
                return {"success": False, "error": "unknown_tool", "message": f"Unknown: {tool_name}"}
            tasks.append(_make_err())
    return await asyncio.gather(*tasks, return_exceptions=False)


def _parse_args(arguments):
    try:
        return json.loads(arguments) if isinstance(arguments, str) else (arguments or {})
    except (json.JSONDecodeError, TypeError):
        return {}


def _fallback_result(text, plan_ms=0):
    """LLM unavailable — fall back to keyword-based intent + single search."""
    from intent import _keyword_fallback
    intent, params, _, _ = _keyword_fallback(text)
    return {
        "success": False,
        "summary": f"LLM 服务暂时不可用，已降级为关键词搜索模式。检测到意图: {intent}",
        "tool_calls": [],
        "data": {},
        "fallback_intent": intent,
        "timing": {"plan_ms": plan_ms, "search_ms": 0, "total_ms": plan_ms},
    }


def _extract_items(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("itemList", "items", "data"):
            val = data.get(key)
            if val is not None:
                return _extract_items(val)
    return []
