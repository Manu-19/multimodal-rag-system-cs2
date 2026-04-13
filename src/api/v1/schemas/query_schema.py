from pydantic import BaseModel, Field
from typing import List, Optional

# ---- Request ----
class QueryRequest(BaseModel):
    query: str = Field(..., description="User query")

class QueryResponse(BaseModel):
    query: str
    answer: str
    retrieved_results: List[dict]