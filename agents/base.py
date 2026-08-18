"""Shared agent runner used by all specialist agents."""

import json
import anthropic
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL
from tools.web_search import execute_tool


def run_agent(
    agent_name: str,
    system_prompt: str,
    user_prompt: str,
    tools: list,
    max_tokens: int = 4096,
) -> dict:
    """
    Run an agent through the full tool-use loop until it returns a final JSON response.
    Returns the parsed dict from the agent's last text block.
    """
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    messages = [{"role": "user", "content": user_prompt}]

    for _ in range(10):  # safety limit on turns
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system_prompt,
            tools=tools,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    text = block.text.strip()
                    # Extract JSON from markdown code fences if present
                    if text.startswith("```"):
                        text = text.split("```")[1]
                        if text.startswith("json"):
                            text = text[4:]
                    return json.loads(text.strip())
            raise ValueError(f"{agent_name}: no text block in final response")

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_str = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })
            messages.append({"role": "user", "content": tool_results})
        else:
            break

    raise RuntimeError(f"{agent_name}: exceeded max tool-use turns")
