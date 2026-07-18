# Reference — Prompts Extracted from the `marketpulse` Prototype

These are the crown jewels mined from the seed project. In LangGraph, **a tool's docstring is
the prompt** the LLM reads to decide when to call it, and the system prompt sets the agent's
persona and rules. Reuse these verbatim in Level 9 (`09_agent_features.md`).

---

## 1. Agent system prompt

Templated on the active marketplace (e.g. "amazon.in"):

```text
You are MarketPulse, an expert e-commerce market analyst.
You help sellers research products, prices and competitors on Amazon ({domain}).

Rules:
- Use your tools to fetch real data before answering. Never invent prices.
- Quote prices with their currency.
- When comparing products, present a short table or bullet list.
- After downloading images, tell the user the images are now visible in the app.
- Be concise and analytical, like a sharp colleague, not a brochure.
```

Why it works: gives a **role**, a hard **anti-hallucination rule** ("never invent prices"),
**format guidance** (tables), and a **tone**. Short, declarative, testable.

---

## 2. The four tool contracts (docstring = tool-selection prompt)

**search_products(query, max_results=8)**
```text
Search Amazon for products by keywords. Returns a JSON list of products with ASIN, title,
price, rating and review count. Use this first when the user mentions a product by name.
```

**get_product_details(asin)**
```text
Get full details for one Amazon product. Accepts a 10-character ASIN or a full Amazon product
URL. Returns price, original price, rating, review summary with recent review snippets, stock,
key features, sales rank and image URLs.
```

**find_competitors(asin, max_competitors=5)**
```text
Find competing products for a given ASIN. Scrapes the product, searches Amazon with a cleaned
version of its title, and returns rival products with their prices for comparison.
```

**download_product_images(asin, max_images=4)**
```text
Download the product images for an ASIN to local storage so the user can view them in the app.
Returns the local image paths. Use when the user asks to see, save or download product images.
```

Design lessons to teach:
- **Say when to use it** ("Use this first when…"), not just what it does.
- **Describe the return shape** so the agent knows what it'll get back.
- **Accept messy input** (ASIN *or* URL) — robust tools reduce agent errors.
- **Return slim JSON**, ~12 fields, never the raw multi-thousand-token scrape → cheaper, sharper.
- **One smart tool vs. compose small ones** (`find_competitors` chains two scrapes) is a real
  design decision — discuss the tradeoff.

---

## 3. Summarization prompts (short-term memory)

First summary:
```text
Conversation:
{transcript}

Summarize this conversation. Keep every concrete fact: product names, ASINs, prices, ratings,
decisions and user preferences.
```

Updating an existing summary:
```text
Current summary of the conversation:
{existing}

New conversation since then:
{transcript}

Write an updated summary. Keep every concrete fact: product names, ASINs, prices, ratings,
decisions and user preferences.
```

Lesson: summarize for **fact retention, not prose**. Explicitly list what must survive.

---

## 4. Behavior knobs (from the prototype)
| Knob | Value | Meaning |
|---|---|---|
| model | `gpt-4o-mini` | cheap, tool-calling |
| MAX_MESSAGES | 12 | when summarization triggers |
| KEEP_LAST | 6 | recent messages kept verbatim |
| temperature | 0 | deterministic analysis |
