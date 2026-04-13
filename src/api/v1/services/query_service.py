# import os
# from dotenv import load_dotenv
# from langchain_core.messages import HumanMessage, SystemMessage
# from langchain_google_genai import ChatGoogleGenerativeAI
# from src.core.db import similarity_search

# load_dotenv()

# # 🔥 STRICT PROMPT
# _SYSTEM_PROMPT = (
#     "You are a strict document QA assistant.\n"
#     "Answer ONLY using the provided context.\n\n"
#     "Rules:\n"
#     "1. If the exact answer is NOT clearly present in the context, respond:\n"
#     "   'No relevant data found regarding the query in the provided documents.'\n"
#     "2. Do NOT infer, guess, or calculate missing values.\n"
#     "3. Ignore partially related data.\n"
#     "4. Only answer if explicitly stated in the context.\n"
#     "5. Always prefer returning 'No relevant data found...' over guessing.\n"
# )

# # LLM singleton
# _llm = ChatGoogleGenerativeAI(
#     model=os.getenv("GOOGLE_LLM_MODEL"),
#     google_api_key=os.getenv("GOOGLE_API_KEY"),
# )


# def query_documents(query: str, k: int = 5, chunk_type: str | None = None) -> dict:

#     # ── Step 1: Retrieve chunks ─────────────────────────────
#     chunks = similarity_search(query, k=k, chunk_type=chunk_type)

#     # ── Step 2: Filter relevant chunks ──────────────────────
#     RELEVANCE_THRESHOLD = 0.75

#     filtered_chunks = [
#         c for c in chunks
#         if c.get("similarity", 0) >= RELEVANCE_THRESHOLD
#     ]

#     # 🚨 If nothing relevant → return immediately
#     if not filtered_chunks:
#         return {
#             "query": query,
#             "answer": f"No relevant data found regarding {query} in the provided documents.",
#             "retrieved_results": chunks
#         }

#     # ── Step 3: Build prompt ────────────────────────────────
#     message_parts = []
#     text_blocks = []
#     sources = []

#     for chunk in filtered_chunks:
#         chunk_type = chunk["chunk_type"]
#         page = chunk.get("page_number")
#         section = chunk.get("section") or "—"
#         source_file = chunk.get("source_file", "")

#         sources.append({
#             "chunk_type": chunk_type,
#             "page_number": page,
#             "section": section,
#             "source_file": source_file,
#             "element_type": chunk.get("element_type"),
#             "similarity": round(chunk.get("similarity", 0), 4),
#         })

#         # TEXT / TABLE
#         if chunk_type in ("text", "table"):
#             label = "TABLE" if chunk_type == "table" else "TEXT"
#             text_blocks.append(
#                 f"[{label} | page {page} | {section}]\n{chunk['content']}"
#             )

#         # IMAGE → already described via VLM, so treat as text
#         elif chunk_type == "image":
#             text_blocks.append(
#                 f"[IMAGE DESCRIPTION | page {page} | {section}]\n{chunk['content']}"
#             )

#     # Add all text
#     if text_blocks:
#         message_parts.append({
#             "type": "text",
#             "text": "\n\n".join(text_blocks),
#         })

#     # Add question
#     message_parts.append({
#         "type": "text",
#         "text": f"\n\nQuestion: {query}",
#     })

#     # ── Step 4: Call LLM ────────────────────────────────────
#     messages = [
#         SystemMessage(content=_SYSTEM_PROMPT),
#         HumanMessage(content=message_parts),
#     ]

#     response = _llm.invoke(messages)

#     content = response.content

#     if isinstance(content, list):
#         answer = " ".join(
#             part["text"] for part in content
#             if isinstance(part, dict) and part.get("type") == "text"
#         )
#     else:
#         answer = content

#     # ── Step 5: Final safety check ──────────────────────────
#     if not answer or "don't know" in answer.lower():
#         answer = f"No relevant data found regarding {query} in the provided documents."

#     # ── Step 6: Return final output ─────────────────────────
#     return {
#         "query": query,
#         "answer": answer,
#         "retrieved_results": chunks
#     }

# import os
# from dotenv import load_dotenv
# from langchain_core.messages import HumanMessage, SystemMessage
# from langchain_google_genai import ChatGoogleGenerativeAI
# from src.api.v1.tools.vector_search import similarity_search

# load_dotenv()

# # 🔥 STRICT PROMPT
# _SYSTEM_PROMPT = (
#     "You are a strict document QA assistant.\n"
#     "Answer ONLY using the provided context.\n\n"
#     "Rules:\n"
#     "1. If the exact answer is NOT clearly present in the context, respond:\n"
#     "   'No relevant data found regarding the query in the provided documents.'\n"
#     "2. Do NOT infer, guess, or calculate missing values.\n"
#     "3. Ignore partially related data.\n"
#     "4. Only answer if explicitly stated in the context.\n"
#     "5. Always prefer returning 'No relevant data found...' over guessing.\n"
# )

# # LLM singleton
# _llm = ChatGoogleGenerativeAI(
#     model=os.getenv("GOOGLE_LLM_MODEL"),
#     google_api_key=os.getenv("GOOGLE_API_KEY"),
# )


# def query_documents(query: str, k: int = 5, chunk_type: str | None = None) -> dict:

#     # ── Step 1: Retrieve chunks ─────────────────────────────
#     chunks = similarity_search(query, k=k, chunk_type=chunk_type)
#     # ── Step 2: Filter relevant chunks ──────────────────────
#     RELEVANCE_THRESHOLD = 0.75

#     filtered_chunks = [
#         c for c in chunks
#         if c.get("similarity", 0) >= RELEVANCE_THRESHOLD
#     ]
#     # ── Build retrieved_results (with image_path support) ───
#     retrieved_results = []

#     for chunk in chunks:  # return ALL retrieved for debugging
#         item = {
#             "chunk_id": chunk.get("id"),
#             "content": chunk.get("content"),
#             "chunk_type": chunk.get("chunk_type"),
#             "page": chunk.get("page_number"),
#             "section": chunk.get("section"),
#             "source": chunk.get("source_file"),
#             "similarity": round(chunk.get("similarity", 0), 4),
#             "created_date": str(chunk.get("created_date")),
#         }

#         # ✅ Include image_path if image exists
#         if chunk.get("chunk_type") == "image":
#             item["image_path"] = chunk.get("image_path")

#         retrieved_results.append(item)

#     # 🚨 If nothing relevant → return immediately
#     if not filtered_chunks:
#         return {
#             "query": query,
#             "answer": f"No relevant data found regarding {query} in the provided documents.",
#             "retrieved_results": retrieved_results
#         }

#     # ── Step 3: Build prompt ────────────────────────────────
#     message_parts = []
#     text_blocks = []

#     for chunk in filtered_chunks:
#         chunk_type = chunk["chunk_type"]
#         page = chunk.get("page_number")
#         section = chunk.get("section") or "—"

#         # TEXT / TABLE
#         if chunk_type in ("text", "table"):
#             label = "TABLE" if chunk_type == "table" else "TEXT"
#             text_blocks.append(
#                 f"[{label} | page {page} | {section}]\n{chunk['content']}"
#             )

#         # IMAGE → already converted to description
#         elif chunk_type == "image":
#             text_blocks.append(
#                 f"[IMAGE DESCRIPTION | page {page} | {section}]\n{chunk['content']}"
#             )

#     # Add context
#     if text_blocks:
#         message_parts.append({
#             "type": "text",
#             "text": "\n\n".join(text_blocks),
#         })

#     # Add question
#     message_parts.append({
#         "type": "text",
#         "text": f"\n\nQuestion: {query}",
#     })

#     # ── Step 4: Call LLM ────────────────────────────────────
#     messages = [
#         SystemMessage(content=_SYSTEM_PROMPT),
#         HumanMessage(content=message_parts),
#     ]

#     response = _llm.invoke(messages)

#     content = response.content

#     if isinstance(content, list):
#         answer = " ".join(
#             part["text"] for part in content
#             if isinstance(part, dict) and part.get("type") == "text"
#         )
#     else:
#         answer = content

#     # ── Step 5: Final safety check ──────────────────────────
#     if not answer or "don't know" in answer.lower():
#         answer = f"No relevant data found regarding {query} in the provided documents."

#     # ── Step 6: Return final output ─────────────────────────
#     return {
#         "query": query,
#         "answer": answer,
#         "retrieved_results": retrieved_results
#     }

# #

from src.api.v1.agents.agent import run_agent


def query_documents(query: str) -> dict:

    agent_output = run_agent(query)

    chunks = agent_output["reranked_docs"]
    answer = agent_output["response"]["answer"]

    retrieved_results = []

    for c in chunks:
        item = {
            "chunk_id": c.get("id"),
            "content": c.get("content"),
            "chunk_type": c.get("chunk_type"),
            "page": c.get("page_number"),
            "section": c.get("section"),
            "source": c.get("source_file"),
            "similarity": round(c.get("similarity", 0), 4),
            "created_date": str(c.get("created_date")),
        }

        if c.get("chunk_type") == "image":
            item["image_path"] = c.get("image_path")

        retrieved_results.append(item)

    return {
        "query": query,
        "answer": answer,
        "retrieved_results": retrieved_results
    }