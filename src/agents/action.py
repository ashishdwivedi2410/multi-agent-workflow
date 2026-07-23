from src.llm import complete_with_tools, continue_after_tool_result
from src.state import TicketState, log
from src.tools import TOOL_SCHEMAS, execute_tool

SYSTEM_PROMPT = """You are an Action Agent for a customer support pipeline.
You resolve tickets by calling the tools available to you when appropriate
(e.g. process_refund, reset_password, lookup_order_status), then writing a
short, friendly customer-facing response summarizing what you did.

Use the provided knowledge-base notes to follow company policy. If the
ticket does not require a tool (e.g. a general question), just answer
directly without calling a tool.

If you previously drafted a response and received reviewer feedback asking
for changes, revise your response to address that feedback directly."""


def action_node(state: TicketState) -> dict:
    ticket = state["ticket_text"]
    kb_notes = "\n".join(state.get("kb_matches", []))
    feedback = state.get("review_feedback", "")
    revision_count = state.get("revision_count", 0)

    user_prompt = f"Ticket:\n{ticket}\n\nRelevant policy notes:\n{kb_notes}"
    if feedback:
        user_prompt += f"\n\nReviewer feedback to address:\n{feedback}"

    response = complete_with_tools(SYSTEM_PROMPT, user_prompt, TOOL_SCHEMAS)

    tool_calls_made = list(state.get("tool_calls_made", []))
    draft_response = ""

    tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

    if tool_use_blocks:
        # Execute the first tool call the model requested, then let it
        # produce a final natural-language response using the result.
        tool_block = tool_use_blocks[0]
        result = execute_tool(tool_block.name, tool_block.input)
        tool_calls_made.append(f"{tool_block.name}({tool_block.input}) -> {result}")

        draft_response = continue_after_tool_result(
            SYSTEM_PROMPT,
            user_prompt,
            response,
            tool_block.id,
            result,
        )
    else:
        draft_response = "".join(
            b.text for b in response.content if b.type == "text"
        )

    return {
        "draft_response": draft_response,
        "tool_calls_made": tool_calls_made,
        "revision_count": revision_count + 1,
        "trace": log(
            state,
            f"[Action] drafted response (attempt {revision_count + 1}), "
            f"{len(tool_use_blocks)} tool call(s) requested",
        ),
    }