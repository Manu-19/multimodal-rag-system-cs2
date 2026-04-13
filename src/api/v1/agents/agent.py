# import os
# from typing import TypedDict, List
# from langchain_core.runnables.graph import MermaidDrawMethod
# import cohere
# from dotenv import load_dotenv
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain_core.prompts import ChatPromptTemplate
# from langgraph.graph import StateGraph, END
# # os.environ["PYPPETEER_CHROMIUM_REVISION"] = "1263111"
# from src.api.v1.tools.tools import TOOLS

# load_dotenv()


# # ── STATE ─────────────────────────────────────────────
# class AgentState(TypedDict):
#     query: str
#     tool: str
#     retrieved_docs: List[dict]
#     reranked_docs: List[dict]
#     response: dict
#     decision : str
#     attempts : int


# # ── HELPER: SAFE CONTENT EXTRACTION ───────────────────
# def extract_text(content):
#     """
#     Handles Gemini response formats:
#     - string
#     - list of dicts [{"type":"text","text":"..."}]
#     """
#     if isinstance(content, list):
#         return " ".join(
#             part.get("text", "")
#             for part in content
#             if isinstance(part, dict)
#         )
#     return content or ""


# # ── NODE 1: PLANNER ───────────────────────────────────
# def planner_node(state: AgentState) -> AgentState:

#     llm = ChatGoogleGenerativeAI(
#         model=os.getenv("GOOGLE_LLM_MODEL"),
#         google_api_key=os.getenv("GOOGLE_API_KEY")
#     )

#     prompt = ChatPromptTemplate.from_messages([
#         ("system",
#          """You are a tool selector.

# Available tools:
# - vector_search → semantic queries
# - fts_search → keywords, abbreviations (ULIP, SIP, EMI)
# - hybrid_search → complex queries (default)

# Rules:
# 1. If query contains short keywords → use fts_search
# 2. If query is long/natural → use vector_search
# 3. If mixed or unclear → use hybrid_search

# Return ONLY tool name.
# """),
#         ("human", "{query}")
#     ])

#     result = (prompt | llm).invoke({"query": state["query"]})

#     content = extract_text(result.content).lower()

#     if "fts" in content:
#         tool = "fts_search"
#     elif "vector" in content:
#         tool = "vector_search"
#     else:
#         tool = "hybrid_search"

#     print(f"[planner] Tool selected: {tool}")

#     return {**state, "tool": tool}

# # ── NODE 2: TOOL EXECUTION ─────────────────────────────
# def tool_node(state: AgentState) -> AgentState:

#     tool_fn = TOOLS.get(state["tool"])

#     docs = tool_fn(state["query"])

#     print(f"[tool] Retrieved {len(docs)} chunks")

#     return {**state, "retrieved_docs": docs}


# # ── NODE 3: RERANK ─────────────────────────────────────
# def rerank_node(state: AgentState) -> AgentState:

#     co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))

#     docs = state["retrieved_docs"]

#     rerank_response = co.rerank(
#         model="rerank-english-v3.0",
#         query=state["query"],
#         documents=[doc["content"] for doc in docs],
#         top_n=3
#     )

#     reranked_docs = [docs[r.index] for r in rerank_response.results]

#     return {**state, "reranked_docs": reranked_docs}

# def check_chunk(state : AgentState)->AgentState:
#     llm = ChatGoogleGenerativeAI(
#         model=os.getenv("GOOGLE_LLM_MODEL"),
#         google_api_key=os.getenv("GOOGLE_API_KEY")
#     )
#     SYSTEM_PROMPT = (
#         f"Check whether the given {state['reranked_docs']} is relevant to the {state['query']} answer only in 'Yes' or 'No'"
#     )
#     answer = llm.invoke(SYSTEM_PROMPT).content
#     print(answer)
#     if "yes" not in answer[0]["text"].lower():
#         state["decision"] = "no"
#     else:
#         state["decision"] = "yes"
#     return {
#         **state
#     }

# def rephrase(state: AgentState):
#     if state["decision"] not in "yes" and state["attempts"]<3:
#         state["attempts"]+=1
#         print(state["attempts"])
#         llm = ChatGoogleGenerativeAI(
#         model=os.getenv("GOOGLE_LLM_MODEL"),
#         google_api_key=os.getenv("GOOGLE_API_KEY")
#     )
#         SYSTEM_PROMPT = (
#             f"Rephrase the {state['query']} in a right way without changing the meaning of the original query"
#     )
#         answer = llm.invoke(SYSTEM_PROMPT).content
#         state["query"] = answer
#         return "retry"
#     else:
#         return "generate"



# # ── NODE 4: GENERATE ANSWER ────────────────────────────
# def generate_node(state: AgentState) -> AgentState:

#     llm = ChatGoogleGenerativeAI(
#         model=os.getenv("GOOGLE_LLM_MODEL"),
#         google_api_key=os.getenv("GOOGLE_API_KEY")
#     )

#     SYSTEM_PROMPT = (
#         "Answer ONLY using the provided context.\n"
#         "If answer not found, say: No relevant data found regarding the query."
#     )

#     context = "\n\n".join([
#         d["content"] for d in state["reranked_docs"]
#     ])

#     prompt = ChatPromptTemplate.from_messages([
#         ("system", SYSTEM_PROMPT),
#         ("human", "Context:\n{context}\n\nQuestion: {query}")
#     ])

#     result = (prompt | llm).invoke({
#         "context": context,
#         "query": state["query"]
#     })

#     # 🔥 FIX here also (important)
#     answer = extract_text(result.content)

#     if not answer or "don't know" in answer.lower():
#         answer = f"No relevant data found regarding {state['query']} in the provided documents."

#     return {**state, "response": {"answer": answer}}


# # ── GRAPH ─────────────────────────────────────────────
# def build_agent():

#     graph = StateGraph(AgentState)

#     graph.add_node("planner", planner_node)
#     graph.add_node("tool", tool_node)
#     graph.add_node("rerank", rerank_node)
#     graph.add_node("check_chunk",check_chunk)
#     graph.add_node("rephrase",rephrase)
#     graph.add_node("generate", generate_node)

#     graph.set_entry_point("planner")

#     graph.add_edge("planner", "tool")
#     graph.add_edge("tool", "rerank")
#     graph.add_edge("rerank", "check_chunk")
#     graph.add_edge("check_chunk","rephrase")
#     graph.add_conditional_edges(
#         "rephrase",
#         rephrase,
#         {
#             "retry" : "planner",
#             "generate" : "generate"
#         }
#     )
#     graph.add_edge("generate", END)

#     return graph.compile()


# agent_graph = build_agent()
# graph_image = agent_graph.get_graph().draw_mermaid_png(
# )

# with open("src/api/v1/agents/agent1.png", "wb") as f:
#     f.write(graph_image)


# # ── ENTRYPOINT ────────────────────────────────────────
# def run_agent(query: str):

#     state: AgentState = {
#         "query": query,
#         "tool": "",
#         "retrieved_docs": [],
#         "reranked_docs": [],
#         "response": {},
#         "decision" : "",
#         "attempts" : 0
#     }

#     final_state = agent_graph.invoke(state)
#     return final_state
import os
from typing import TypedDict, List
from dotenv import load_dotenv

import cohere
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from src.api.v1.tools.tools import TOOLS

load_dotenv()

# ─────────────────────────────────────────────────────
# STATE
# ─────────────────────────────────────────────────────
class AgentState(TypedDict):
    query: str
    tool: str
    retrieved_docs: List[dict]
    reranked_docs: List[dict]
    response: dict
    decision: str
    attempts: int


# ─────────────────────────────────────────────────────
# HELPER: SAFE GEMINI OUTPUT EXTRACTION
# ─────────────────────────────────────────────────────
def extract_text(content):
    """
    Handles Gemini formats:
    - string
    - list of dicts [{"type":"text","text":"..."}]
    """
    if isinstance(content, list):
        return " ".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
        )
    return content or ""


# ─────────────────────────────────────────────────────
# NODE 1: PLANNER
# ─────────────────────────────────────────────────────
def planner_node(state: AgentState) -> AgentState:
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_LLM_MODEL"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are a tool selector.

Available tools:
- vector_search → semantic queries
- fts_search → keyword/abbreviation queries
- hybrid_search → complex or unclear queries

Return ONLY the tool name.
"""
        ),
        ("human", "{query}")
    ])

    result = (prompt | llm).invoke({"query": state["query"]})
    tool_text = extract_text(result.content).lower()

    if "fts" in tool_text:
        tool = "fts_search"
    elif "vector" in tool_text:
        tool = "vector_search"
    else:
        tool = "hybrid_search"

    print(f"[planner] Selected tool: {tool}")
    return {**state, "tool": tool}


# ─────────────────────────────────────────────────────
# NODE 2: TOOL EXECUTION
# ─────────────────────────────────────────────────────
def tool_node(state: AgentState) -> AgentState:
    tool_fn = TOOLS.get(state["tool"])
    docs = tool_fn(state["query"])

    print(f"[tool] Retrieved {len(docs)} docs")
    return {**state, "retrieved_docs": docs}


# ─────────────────────────────────────────────────────
# NODE 3: RERANK (SAFE)
# ─────────────────────────────────────────────────────
def rerank_node(state: AgentState) -> AgentState:
    docs = state["retrieved_docs"]

    # ✅ Guard against empty retrieval
    if not docs:
        print("[rerank] No documents found")
        return {**state, "reranked_docs": [], "decision": "no"}

    co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))

    response = co.rerank(
        model="rerank-english-v3.0",
        query=state["query"],
        documents=[doc["content"] for doc in docs],
        top_n=min(3, len(docs)),
    )

    reranked_docs = [docs[r.index] for r in response.results]
    return {**state, "reranked_docs": reranked_docs}


# ─────────────────────────────────────────────────────
# NODE 4: CHECK RELEVANCE
# ─────────────────────────────────────────────────────
def check_chunk(state: AgentState) -> AgentState:
    if not state["reranked_docs"]:
        state["decision"] = "no"
        return state

    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_LLM_MODEL"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )

    prompt = (
        f"Check whether the following context is relevant.\n\n"
        f"Context:\n{state['reranked_docs']}\n\n"
        f"Question:\n{state['query']}\n\n"
        f"Answer ONLY with Yes or No."
    )

    answer = extract_text(llm.invoke(prompt).content).lower()
    state["decision"] = "yes" if "yes" in answer else "no"

    print(f"[check_chunk] Decision: {state['decision']}")
    return state


# ─────────────────────────────────────────────────────
# ROUTER: DECISION AFTER CHECK
# ─────────────────────────────────────────────────────
def decision_router(state: AgentState) -> str:
    if state["decision"] == "yes":
        return "generate"
    return "rephrase"


# ─────────────────────────────────────────────────────
# NODE 5: REPHRASE QUERY
# ─────────────────────────────────────────────────────
def rephrase_node(state: AgentState) -> AgentState:
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_LLM_MODEL"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )

    prompt = (
        f"Rephrase the following query without changing its meaning:\n"
        f"{state['query']}"
    )

    new_query = extract_text(llm.invoke(prompt).content)
    state["query"] = new_query
    state["attempts"] += 1

    print(f"[rephrase] Attempt {state['attempts']}: {new_query}")
    return state


# ─────────────────────────────────────────────────────
# ROUTER: LOOP CONTROL
# ─────────────────────────────────────────────────────
def rephrase_router(state: AgentState) -> str:
    if state["attempts"] < 3:
        return "retry"
    return "generate"


# ─────────────────────────────────────────────────────
# NODE 6: GENERATE ANSWER
# ─────────────────────────────────────────────────────
def generate_node(state: AgentState) -> AgentState:
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_LLM_MODEL"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )

    context = "\n\n".join(d["content"] for d in state["reranked_docs"])

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Answer ONLY using the provided context. "
            "If no answer exists, say: No relevant data found."
        ),
        ("human", "Context:\n{context}\n\nQuestion:\n{query}")
    ])

    result = (prompt | llm).invoke({
        "context": context,
        "query": state["query"],
    })

    answer = extract_text(result.content)
    if not answer:
        answer = "No relevant data found regarding the query."

    return {**state, "response": {"answer": answer}}


# ─────────────────────────────────────────────────────
# GRAPH
# ─────────────────────────────────────────────────────
def build_agent():
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("tool", tool_node)
    graph.add_node("rerank", rerank_node)
    graph.add_node("check_chunk", check_chunk)
    graph.add_node("rephrase", rephrase_node)
    graph.add_node("generate", generate_node)

    graph.set_entry_point("planner")

    graph.add_edge("planner", "tool")
    graph.add_edge("tool", "rerank")
    graph.add_edge("rerank", "check_chunk")

    # ✅ YES → generate, NO → rephrase
    graph.add_conditional_edges(
        "check_chunk",
        decision_router,
        {
            "generate": "generate",
            "rephrase": "rephrase",
        }
    )

    # ✅ Retry loop for rephrase
    graph.add_conditional_edges(
        "rephrase",
        rephrase_router,
        {
            "retry": "planner",
            "generate": "generate",
        }
    )

    graph.add_edge("generate", END)
    return graph.compile()


# ─────────────────────────────────────────────────────
# ENTRYPOINT
# ─────────────────────────────────────────────────────
agent_graph = build_agent()


def run_agent(query: str):
    state: AgentState = {
        "query": query,
        "tool": "",
        "retrieved_docs": [],
        "reranked_docs": [],
        "response": {},
        "decision": "",
        "attempts": 0,
    }

    return agent_graph.invoke(state)