# 📄 Hybrid RAG Assistant

Upload text or PDF documents, ask questions about them, and get answers grounded in those
documents, together with the passages the answer was based on. Retrieval blends semantic (vector)
similarity with keyword matching, and a slider lets you change the balance between the two.

**Live demo:** https://hybridrag-commander-smart-eagle.streamlit.app/

> The demo is a public app. Please do not upload confidential documents to it.

![Hybrid RAG Assistant](screenshots/hybridrag-app.png)

---

## What it does

- Accepts several `.txt` and `.pdf` files at once and builds a searchable index in memory.
- Answers using only the retrieved text. If the answer is not in the documents, the model is told to
  reply "Answer not found in provided documents."
- Shows the three passages that were given to the model, with the file name, the hybrid score and
  the question's words highlighted, so you can check the answer against the source.
- Keeps the last three question and answer pairs in the prompt, so a follow-up can refer to an
  earlier answer (within one browser session).
- Lets you set the weight α between vector and keyword scoring (default 0.7).

## How retrieval works

1. Each document is split into 500-character chunks with a 50-character overlap. Every chunk
   remembers which file it came from.
2. Chunks are embedded with `all-MiniLM-L6-v2` and stored in a FAISS index.
3. For a question, the 6 chunks closest to it by vector distance are fetched.
4. Those 6 chunks are re-ranked with a blended score:

   ```
   HybridScore = α · VectorSim + (1 − α) · KeywordScore

   VectorSim    = 1 / (1 + FAISS L2 distance)       (higher is closer)
   KeywordScore = share of the question's words that appear in the chunk
   ```

   With α = 1 only the vector score counts, with α = 0 only the keyword score counts.
5. The top 3 chunks become the context. Together with the last three question and answer pairs
   they are sent to a language model hosted on Groq, which writes the answer.

Note that step 3 picks the candidates by vector search alone. The keyword score re-orders those
6 candidates but cannot bring in a chunk that the vector search missed.

## Tech stack

| Component | Technology |
|---|---|
| Interface | Streamlit |
| Orchestration | LangChain |
| Vector store | FAISS (`faiss-cpu`), in memory |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| LLM | Groq-hosted model, `openai/gpt-oss-120b` by default (set with `GROQ_MODEL`) |
| PDF loading | `pypdf` |
| Language | Python 3.11 or newer |
| Hosting | Streamlit Community Cloud |

## Run it locally

You need Python 3.11 or newer and a free Groq API key.

```bash
git clone https://github.com/joneslokouba-ui/HybridRAG
cd HybridRAG
uv sync
```

Create a file `.streamlit/secrets.toml` containing your key (this file must never be committed):

```toml
GROQ_API_KEY = "your-key-here"
# optional, to use another Groq model: GROQ_MODEL = "qwen/qwen3.6-27b"
```

Then start the app:

```bash
uv run streamlit run app.py
```

## Limitations

- **Keyword matching is simple.** The question is split on spaces, so punctuation stays attached
  to words ("SAGD?" does not match "SAGD"), common words such as "the" count, and a word matches
  even inside a longer word.
- **Follow-up questions are not rewritten.** Retrieval uses only the current question, so a vague
  follow-up such as "summarise that" can retrieve unrelated passages even though the previous
  answers are in the prompt.
- **The sources shown are the retrieved passages**, not citations written by the model. They are
  the context the model received, and PDF page numbers are not shown.
- Conversation history lives in the browser session and is lost on refresh. Changing the slider
  re-submits the current question.
- The index is cached by file name, so two different uploads with the same name can share an
  index. Uploaded files are written to temporary files and not cleaned up.
- Groq retires models from time to time (the Llama 3.3 70B model this app first used was shut
  down in August 2026), so the model name is a setting and not hard-coded.
- No automated tests and no quantitative evaluation of retrieval quality yet.

## Roadmap

- Rewrite follow-up questions using the conversation before retrieval.
- Cache the index by file content instead of file name, and clean up temporary files.
- Proper tokenisation for the keyword score, or a BM25 retriever, so keywords can also find
  chunks the vector search missed.
- Evaluate retrieval with a small labelled question set (precision at k) and compare α values.
- Cross-encoder re-ranking, a persistent vector database, and tests.

## Related work

- [`HybridRAG-1`](https://github.com/joneslokouba-ui/HybridRAG-1) is the earlier local version
  that runs on Ollama.
- Module 2 of my [AI engineering portfolio](https://github.com/joneslokouba-ui/ai-engineering-portfolio)
  uses the same scoring formula inside a multi-agent supervisor system. This repository is the
  standalone assistant.

## License

Apache-2.0

## Author

Jones