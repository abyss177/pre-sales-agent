"""LangGraph 流程编排：Router → SDR → 条件 → Pricing → Compliance → 输出。"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.compliance_agent import ComplianceAgent
from app.agents.pricing_agent import PricingAgent
from app.agents.sdr_agent import SDRAgent
from app.utils import logger

log = logger.get_logger(__name__)


class GraphState(TypedDict, total=False):
    session_id: int
    message_id: int
    user_input: str
    history: list
    rounds: int
    requirements: dict
    requirements_complete: bool
    recommendation: str
    quotation: dict
    compliance_result: dict
    final_output: str
    next_step: str
    error: str


def build_graph(db: AsyncSession, session_id: int):
    """构建 LangGraph 图，节点闭包绑定本次会话的 db 和 session_id。"""
    sdr = SDRAgent(db, session_id)
    pricing = PricingAgent(db, session_id)
    compliance = ComplianceAgent(db, session_id)

    async def sdr_node(state: GraphState) -> dict:
        return await sdr.process(state)

    async def pricing_node(state: GraphState) -> dict:
        return await pricing.process(state)

    async def compliance_node(state: GraphState) -> dict:
        return await compliance.process(state)

    async def condition(state: GraphState) -> str:
        ns = state.get("next_step")
        if state.get("requirements_complete"):
            return "pricing"
        if ns in ("end", "wait_user"):
            return "output"
        return "sdr"

    async def output_node(state: GraphState) -> dict:
        final = state.get("final_output", "")
        # 高意向但继续流程时，附加转人工提示（不阻断）
        if state.get("next_step") == "transfer_human":
            final = final + "\n\n（检测到高意向，已同步给人工顾问优先跟进。）"
        return {"final_output": final, "next_step": "end"}

    builder = StateGraph(GraphState)
    builder.add_node("sdr", sdr_node)
    builder.add_node("pricing", pricing_node)
    builder.add_node("compliance", compliance_node)
    builder.add_node("output", output_node)

    builder.add_edge(START, "sdr")
    builder.add_conditional_edges("sdr", condition, {
        "sdr": "sdr", "pricing": "pricing", "output": "output",
    })
    builder.add_edge("pricing", "compliance")
    builder.add_edge("compliance", "output")
    builder.add_edge("output", END)

    return builder.compile()


async def run_agent(
    db: AsyncSession,
    session_id: int,
    user_input: str,
    history: list,
    rounds: int = 0,
) -> dict:
    """一键跑完整 Agent 流程，返回最终 state。"""
    graph = build_graph(db, session_id)
    initial: GraphState = {
        "session_id": session_id,
        "user_input": user_input,
        "history": history,
        "rounds": rounds,
        "requirements": {},
        "requirements_complete": False,
    }
    try:
        return await graph.ainvoke(initial)
    except Exception as e:
        log.error(f"Agent 流程异常: {e}")
        return {
            "final_output": "系统繁忙，请稍后再试，或转人工顾问为您服务。",
            "next_step": "end",
            "error": str(e),
        }
