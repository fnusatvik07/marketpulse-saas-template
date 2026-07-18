# 06 — The AI agent (`POST /v1/extract`)

## The concept
The actual **product** is a natural-language Amazon market-research endpoint. A
customer POSTs a question; a **LangGraph ReAct agent** decides which Amazon tools to
call, fetches real (or mock) data, and returns a written answer plus the structured
tool results. It's key-authenticated and rate-limited like every `/v1` call.

## The endpoint
```python
# backend/app/routers/v1.py
@router.post("/extract")
def extract(body: ExtractRequest, tenant_id: str = Depends(enforce_rate_limit)):
    from ..agent import extract as extract_svc   # lazy import — heavy LLM stack
    return extract_svc.run(body.query, body.marketplace)
```
- `enforce_rate_limit` runs first → API-key auth + quota (see `04`).
- The LLM stack is imported **lazily** so it only loads when actually used.
- Request model `ExtractRequest`: `query: str`, `marketplace: str = "in"`.

## The agent — LangGraph `create_react_agent`
```python
# backend/app/agent/extract.py :: run
llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)   # default gpt-4o-mini
agent = create_react_agent(llm, ALL_TOOLS)
result = agent.invoke({"messages": [
    SystemMessage(content=SYSTEM_PROMPT.format(domain=label)),
    HumanMessage(content=query),
]})
```
- **ReAct** = the LLM reasons, calls a tool, reads the result, repeats, then answers.
- **Stateless**: no conversation memory — each API call is independent.
- `temperature=0` for deterministic, analytical answers.
- The system prompt tells it to *use tools before answering, never invent prices,
  quote currency, be concise*.

## The 4 Oxylabs tools
Defined in `backend/app/agent/tools.py` (`ALL_TOOLS`). Each tool's **docstring** is
the prompt the LLM reads to decide when to call it.

| tool | what it does |
|---|---|
| `search_products(query, max_results=8)` | Search Amazon by keywords → list of `{asin, title, price, currency, rating, reviews_count, …}` |
| `get_product_details(asin)` | Full details for one ASIN (or product URL): price, rating, review summary, stock, features, sales rank, images |
| `find_competitors(asin, max_competitors=5)` | Scrape the product, re-search with a cleaned title, return rivals + `price_diff_vs_main` |
| `download_product_images(asin, max_images=4)` | Download an ASIN's images to local storage, return their paths |

All four call `oxylabs_client.scrape(source, query)` under the hood, where `source`
is `amazon_search` or `amazon_product`. Each tool is wrapped in `@safe`, so a
failure **returns** an error JSON instead of raising mid-turn.

## Mock mode vs live mode
`backend/app/agent/config.py`:
```python
OXYLABS_MOCK = (
    os.getenv("OXYLABS_MOCK", "").lower() == "true"
    or not (OXYLABS_USERNAME and OXYLABS_PASSWORD)
)
```
- **Mock mode** (default when no Oxylabs creds): `oxylabs_client.scrape` serves
  saved fixtures — `agent/fixtures/search_raw.json` and `product_raw.json` — so the
  whole thing works offline with **zero scraping credits** (you still need an OpenAI key).
- **Live mode** (Oxylabs `OXYLABS_USERNAME`/`OXYLABS_PASSWORD` set): `scrape` POSTs
  to `https://realtime.oxylabs.io/v1/queries` for real Amazon data.

The response carries a `mock` boolean; the Playground UI shows `⚠️ mock data` vs
`🟢 live Amazon data` accordingly.

## Marketplaces
`marketplace` selects the Amazon domain/currency (`config.MARKETPLACES`): `in`
(amazon.in / INR, default), `com` (USD), `co.uk` (GBP), `de` (EUR), `ca`, `com.au`,
`ae`, `co.jp`.

## Example request
```bash
curl -X POST https://marketpulse-api-...run.app/v1/extract \
  -H "X-API-Key: mp_live_Qx9aB7cD2eF4gH6jK8mN0pQ2rS4tU6vW" \
  -H "Content-Type: application/json" \
  -d '{"query": "Find wireless earbuds under 1500 and show the top 3 with prices", "marketplace": "in"}'
```

## Example (abbreviated) response
Shape from `extract.py::run` — `{query, marketplace, answer, steps, mock}`. The
`steps` array holds each tool's structured result; values below are from the
bundled fixtures:
```json
{
  "query": "Find wireless earbuds under 1500 and show the top 3 with prices",
  "marketplace": "in",
  "mock": true,
  "answer": "Here are the top 3 wireless earbuds under ₹1500 on amazon.in:\n\n| Product | Price | Rating |\n|---|---|---|\n| boAt Airdopes 219 | ₹899 | 3.9 (5,400 reviews) |\n| OnePlus Nord Buds 3r | ₹1,999* | 4.3 (45,800) |\n| VARNIADR TWS Earbuds | ₹349 | 3.8 |\n\n*OnePlus is just over budget — the boAt Airdopes 219 is the strongest sub-₹1500 pick.",
  "steps": [
    {
      "tool": "search_products",
      "result": {
        "query": "wireless earbuds",
        "products": [
          { "asin": "B0FC2YFSN4", "title": "Boat Airdopes 219, 4Mics ENx, 40H Battery…",
            "price": 899, "currency": "INR", "rating": 3.9, "reviews_count": 5400 },
          { "asin": "B0GXNT6HDR", "title": "VARNIADR Wireless Earbuds Bluetooth 5.3 TWS…",
            "price": 349, "currency": "INR", "rating": 3.8, "reviews_count": 38 },
          { "asin": "B0FMDL81GS", "title": "OnePlus Nord Buds 3r TWS Earbuds…",
            "price": 1999, "currency": "INR", "rating": 4.3, "reviews_count": 45800 }
        ]
      }
    }
  ]
}
```
The Playground renders each product in `steps[].result` as a `ProductCard` and the
`answer` as markdown.

## LangSmith tracing
If `LANGSMITH_API_KEY` is set, `backend/app/config.py` exports the LangSmith env
vars (`LANGSMITH_TRACING`, `LANGSMITH_ENDPOINT`, `LANGSMITH_PROJECT` = `marketpulse`,
plus `LANGCHAIN_*` legacy aliases) so every agent run is **traced** in LangSmith —
you can inspect each reasoning step and tool call. Tracing is optional; the agent
runs fine without it.
