
import json
import hashlib
import os

from pathlib import Path
from typing import Optional, Any

from dotenv import load_dotenv
import sys
from langchain.mcp import MCPAdapter
from langchain_groq import ChatGroq
from langchain.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
from src.database.config import supabase
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


MCP_CONFIG = {
    "mcpServers": {
        "customer": {
            "command": sys.executable,
            "args": ["-m", "src.MCP.customer_service_mcp"],
            "env": {
                "SUPABASE_URL": os.environ["SUPABASE_URL"],
                "SUPABASE_KEY": os.environ["SUPABASE_KEY"]
            }
        },
        "policy": {
            "command": sys.executable,
            "args": ["-m", "src.MCP.policy_mcp"]
        },
        "email": {
            "command": sys.executable,
            "args": ["-m", "src.MCP.email_mcp"],
            "env": {
                "SUPABASE_URL": os.environ["SUPABASE_URL"],
                "SUPABASE_KEY": os.environ["SUPABASE_KEY"],
                "SMTP_HOST": os.environ["SMTP_HOST"],
                "SMTP_PORT": os.environ["SMTP_PORT"],
                "SMTP_EMAIL": os.environ["SMTP_EMAIL"],
                "SMTP_APP_PASSWORD": os.environ["SMTP_APP_PASSWORD"]
            }
        }
    }
}


checkpointer = InMemorySaver()


class SupportState(MessagesState):
    draft_id: Optional[str]
    recipient: Optional[str]
    subject: Optional[str]
    body: Optional[str]
    content_hash: Optional[str]
    approval: Optional[dict]
    approval_result: Optional[dict]


def parse_tool_content(content: Any) -> Optional[dict]:

    if isinstance(content, dict):
        return content

    if isinstance(content, str):
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                return data
        except (ValueError, TypeError):
            return None

    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("text"):
                try:
                    data = json.loads(item["text"])
                    if isinstance(data, dict):
                        return data
                except (ValueError, TypeError):
                    continue

    return None


def extract_draft(messages):

    recent_tool_messages = []

    for message in reversed(messages):

        if isinstance(message, ToolMessage):
            recent_tool_messages.append(message)
        elif recent_tool_messages:
            break

    for message in recent_tool_messages:

        name = getattr(message, "name", "") or ""

        if not name.endswith("create_email_draft"):
            continue

        data = parse_tool_content(message.content)

        if data and data.get("draft_id") and data.get("content_hash"):
            return data

    return None


def calculate_content_hash(recipient, subject, body):

    content = f"{recipient}\n{subject}\n{body}"

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def build_graph(tools):

    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0
    )

    safe_tools = [
        tool for tool in tools
        if not (
            tool.name.endswith("send_email")
            or tool.name.endswith("record_human_approval")
        )
    ]

    send_tool = next(
        (
            tool for tool in tools
            if tool.name.endswith("send_email")
        ),
        None
    )

    if send_tool is None:
        raise RuntimeError("Email send tool was not discovered")

    llm_with_tools = llm.bind_tools(safe_tools)

    async def agent(state: SupportState):

        system_message = SystemMessage(
            content="""
            You are a professional company customer support AI agent.

            If the user provides a customer name, use get_customer_by_name.

            Retrieve customer orders using get_customer_orders.

            Use check_refund_eligibility only for preliminary
            eligibility information.

            Use search_refund_policy to retrieve company policy.

            Never invent customer or order information.

            Never treat order_date as delivery_date.

            Never confirm final refund eligibility when
            required information is missing.

            Create an email draft when requested.

            Never send an email.

            Never claim that an email has been sent.

            Never approve an email yourself.
            """
        )

        response = await llm_with_tools.ainvoke(
            [system_message] + state["messages"]
        )

        return {"messages": [response]}

    def approval_node(state: SupportState):

        draft = extract_draft(state["messages"])

        if not draft:
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Draft information unavailable"
                }
            }

        decision = interrupt({
            "message": "Review this email before sending.",
            "draft_id": draft["draft_id"],
            "recipient": draft["recipient"],
            "subject": draft["subject"],
            "body": draft["body"],
            "content_hash": draft["content_hash"]
        })

        return {
            "draft_id": draft["draft_id"],
            "recipient": draft["recipient"],
            "subject": draft["subject"],
            "body": draft["body"],
            "content_hash": draft["content_hash"],
            "approval": decision
        }

    async def process_approval(state: SupportState):

        decision = state.get("approval") or {}

        approved = decision.get("approved")
        approver_id = decision.get("approver_id")

        if not isinstance(approved, bool):
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Invalid approval decision"
                }
            }

        if not approver_id or not isinstance(approver_id, str):
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Authenticated approver identity is missing"
                }
            }

        draft_id = state["draft_id"]
        reviewed_hash = state["content_hash"]

        response = (
            supabase.table("email_logs")
            .select("*")
            .eq("id", draft_id)
            .limit(1)
            .execute()
        )

        if not response.data:
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Draft not found"
                }
            }

        draft = response.data[0]

        current_hash = calculate_content_hash(
            draft["recipient"],
            draft["subject"],
            draft["body"]
        )

        if (
            current_hash != reviewed_hash
            or current_hash != draft["content_hash"]
        ):
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Email changed after review"
                }
            }

        approval_status = "approved" if approved else "rejected"

        update_data = {
            "approval_status": approval_status,
            "reviewed_by": approver_id,
            "reviewed_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
            "approved_by": approver_id if approved else None,
            "approved_at": (
                __import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ).isoformat()
                if approved else None
            )
        }

        updated = (
            supabase.table("email_logs")
            .update(update_data)
            .eq("id", draft_id)
            .eq("status", "draft")
            .eq("approval_status", "pending")
            .eq("content_hash", reviewed_hash)
            .select("id")
            .execute()
        )

        if not updated.data:
            return {
                "approval_result": {
                    "status": "error",
                    "message": "Draft was already reviewed or changed"
                }
            }

        if not approved:
            return {
                "approval_result": {
                    "status": "rejected",
                    "message": "Email rejected. It was not sent."
                }
            }

        send_result = await send_tool.ainvoke({
            "draft_id": draft_id
        })

        return {
            "approval_result": {
                "status": "approved",
                "send_result": send_result
            }
        }

    def after_tools(state: SupportState):

        draft = extract_draft(state["messages"])

        if draft:
            return "approval"

        return "agent"

    graph = StateGraph(SupportState)

    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(safe_tools))
    graph.add_node("approval", approval_node)
    graph.add_node("process_approval", process_approval)

    graph.add_edge(START, "agent")

    graph.add_conditional_edges(
        "agent",
        tools_condition
    )

    graph.add_conditional_edges(
        "tools",
        after_tools,
        {
            "approval": "approval",
            "agent": "agent"
        }
    )

    graph.add_edge("approval", "process_approval")
    graph.add_edge("process_approval", END)

    return graph.compile(
        checkpointer=checkpointer
    )


async def run_agent(
    user_message: str,
    thread_id: str
):

    async with MCPAdapter(MCP_CONFIG) as adapter:

        tools = await adapter.list_tools()

        app = build_graph(tools)

        result = await app.ainvoke(
            {
                "messages": [
                    ("user", user_message)
                ]
            },
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

        return result


async def resume_agent(
    thread_id: str,
    approved: bool,
    approver_id: str
):

    if not isinstance(approved, bool):
        raise ValueError("Approval must be True or False")

    if not approver_id or not approver_id.strip():
        raise ValueError("Authenticated approver identity is required")

    async with MCPAdapter(MCP_CONFIG) as adapter:

        tools = await adapter.list_tools()

        app = build_graph(tools)

        result = await app.ainvoke(
            Command(
                resume={
                    "approved": approved,
                    "approver_id": approver_id
                }
            ),
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

        return result
