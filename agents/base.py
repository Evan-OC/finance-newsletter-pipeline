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
            text = "".join(b.text for b in response.content if hasattr(b, "text")).strip()

            # Strip a markdown code fence if present. Line-based (not str.split("```"))
            # so a degenerate response like a bare "```" doesn't collapse to "".
            if text.startswith("```"):
                lines = text.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                text = "\n".join(lines).strip()

            # Tolerate stray prose around the JSON object.
            if not text.startswith("{"):
                start, end = text.find("{"), text.rfind("}")
                if start != -1 and end != -1:
                    text = text[start:end + 1]

            try:
                return json.loads(text)
            except json.JSONDecodeError:
                pass  # fall through to the retry nudge below

            # Empty, fence-mangled, or malformed JSON -- give the model a chance to
            # recover instead of crashing the whole agent.
            messages.append({"role": "assistant", "content": response.content})
            messages.append({
                "role": "user",
                "content": "Your last response was empty or not valid JSON. Return ONLY the JSON object specified in your instructions -- no prose, no markdown code fences.",
            })
            continue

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
