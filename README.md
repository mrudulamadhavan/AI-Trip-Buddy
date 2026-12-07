# ✈️ Trip Buddy

> AI trip planner for friend groups: an **LLM agent that uses RAG, SQLite and MCP tools for exact cost maths, long-term memory, and A2A delegation to a local-guide agent**.

## Demo

![Trip Buddy demo](assets/demo.gif)


## Architecture

```mermaid
flowchart LR
    Q[Question<br/>4 friends · ₹12,000 · Goa · 3 nights] --> A[Agent<br/>ReAct loop · LLM]
    A -- retrieve tips --> R[(ChromaDB<br/>travel notebook)]
    A -- MCP tool calls --> M[MCP server]
    M --> D[(SQLite<br/>places · stays · costs)]
    M --> C[cost tool<br/>exact arithmetic]
    A -- A2A --> G[Local Guide agent]
    A <-- recall / save --> L[(Long-term memory)]
    A --> O[Answer<br/>cost per person · within budget? · tips]
```

Data flow: 
> **question → retrieve tips + look up prices → compute cost with a tool → LLM writes the answer → memory saves what's worth keeping.**

## Technical win

> * **Moved all arithmetic out of the LLM and into a validated tool, so cost answers are exact instead of "usually close".** Edge cases like 3 friends needing 2 rooms are handled in code and covered by tests (Goa ₹11,800, Manali ₹20,866.67).

> * RAG adds monsoon/landslide warnings the bare model skips; long-term memory survives restarts ; the agent keeps working when the A2A guide is offline.



    
<h4>Project layout </h4>

| # | File | Adds | Key? |
|---|---|---|---|
| 01 | `trip_01_sqlite_basics.py` | schema, JOINs | no |
| 02 | `trip_02_embeddings_basics.py` | embeddings, cosine similarity | no |
| 03 | `trip_03_chromadb_retrieval.py` | vector DB + metadata filters | no |
| 04 | `trip_04_llm_chain.py` | LCEL chain (LLM does the maths) | yes |
| 05 | `trip_05_rag_chain.py` | RAG vs no-RAG | yes |
| 06 | `trip_06_tool_calling.py` | `@tool` + tool loop | yes |
| 07 | `trip_07_multi_chain.py` | DB → tool → chain → chain | yes |
| 08 | `trip_08_full_agent.py` | full agent: DB + RAG + tools + UI | yes |
| 09 | `trip_09_mcp_client_demo.py` | MCP by hand | no |
| 10 | `trip_10_mcp_agent.py` | agent using MCP tools | yes |
| 11 | `trip_11_memory_types.py` | 4 memory types | no |
| 12 | `trip_12_memory_pipeline.py` | memory pipeline | yes |
| 13 | `trip_13_memory_agent.py` | agent that remembers you | yes |
| 14 | `trip_14_a2a_client_demo.py` | A2A by hand | yes |
| 15 | `trip_15_a2a_agent.py` | MCP + A2A | yes |


Shared: Set `OPENAI_MODEL` in `.env` to change the model.




-- **Mrudula A P**
