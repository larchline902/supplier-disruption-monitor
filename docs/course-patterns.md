# Course patterns we follow

A summary, in our own words, of what the course taught and how this project should use it. The assessors grade the use of these concepts, so prefer them over other frameworks.

## Concepts by lecture
- **L1, taxonomy.** Augmented LLM (model plus tools plus memory), chatbot, copilot, workflow (orchestration fixed in code), agent (the model decides the next step), multi-agent. We build a workflow first and make only the steps agentic that need choices.
- **L2, prompting.** Be specific about role, audience and output format. Few-shot examples, step-by-step reasoning when it helps, negative instructions, and "ask, don't invent". The system prompt defines behaviour; conversation memory is the message list sent again on every call.
- **L3, retrieval (RAG).** See below.
- **L4, adaptation ladder.** Prompt first, then retrieval, then supervised fine-tuning, then reinforcement learning. Take the smallest step that fixes the problem. Build the evaluation set before changing anything, and always test on inputs the system has not seen.
- **L5, harnesses.** See below.
- **L6, design patterns, evaluation, safety.** Slides not yet available; this file will be updated.

## Retrieval (L3)
- Ingestion: extract clean text, split into chunks with overlap so a fact on a boundary is not cut in half, keep metadata (source name, chunk index) with every chunk for citations.
- The hands-on chunks by words (about 60 words with 15 words of overlap) and embeds every chunk in batches (it used OpenAI's `text-embedding-3-small`; we use the local `all-MiniLM-L6-v2`).
- Similarity is cosine similarity. Retrieval embeds the query, scores every chunk, sorts, and keeps the top k (3 to 10) above a relevance threshold. At our scale a flat file and a Python loop is enough; Chroma or FAISS is optional.
- Hybrid retrieval: also rank by keyword score (BM25) and merge the two rankings with Reciprocal Rank Fusion. This was taught but is not in the hands-on code, so we write it ourselves.
- Prompt: put the retrieved chunks first as numbered sources, each labelled with its source name, then the question. The system prompt says: answer only from the sources, cite them as [1], [2], and say so when the sources do not contain the answer.
- Known failure: the right fact exists but falls outside the top k or across a chunk boundary. A system prompt lowers invented answers but does not guarantee grounding, so validate outputs where grounding matters.

## Harness and tools (L5)
- Agent = model plus harness. The harness keeps the message history, constrains the output shape, runs tool calls, appends results and loops.
- Structured output: define a Pydantic model and pass it as `output_type` to a pydantic-ai `Agent`. Constrained decoding guarantees the shape, not the correctness, so validate values afterwards.
- Model names in pydantic-ai carry a provider prefix. The hands-ons used `openai:gpt-5.4-nano` (L5) and `openai:gpt-4.1-mini` (L3); we use `anthropic:claude-haiku-5-5` and `anthropic:claude-sonnet-5-5` (see `docs/decisions.md`). Switching provider is a change of this string. Instructions (the system prompt) are passed separately from the user content.
- Tools: register plain functions with `@agent.tool_plain`. Name, docstring and argument types are sent to the model every turn, so the docstring is a prompt: say when to use the tool and how it differs from similar tools. A vague docstring changes which tool the model picks.
- Errors are results: when a tool gets a bad argument it returns a message such as "No supplier called X. Known suppliers: A, B, C." The model reads it and recovers on the next step. Raising an exception ends the run.
- Several tool calls can come back in one model response; one model call, several results.
- Budget: run with `usage_limits=UsageLimits(request_limit=N)`. Without a limit an agent can loop forever. Each step resends the whole conversation, so cost grows quickly with the number of steps. Decide what happens when the limit trips.
- Few general tools give the model freedom; many narrow tools are easier to audit. For a supply chain team, narrow and auditable is the better default.
- MCP lets a separate process serve the tool list. To the model the tools look the same. Tool results, like news text, can carry prompt injection.
- The key is loaded with `python-dotenv` from a local `.env`.
