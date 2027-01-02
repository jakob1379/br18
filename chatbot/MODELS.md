# Models

Three roles, each an OpenAI-compatible endpoint. `python -m legalbot.bootstrap` (run by
`scripts/demo_legoleze.sh --steps start`) registers them in WeKnora.

| Variable | Meaning |
|---|---|
| `LLM_BASE_URL`, `LLM_MODEL` | chat; the model must support tool calls (the agent searches with them) |
| `LLM_API_KEY` | optional |
| `EMBED_BASE_URL`, `EMBED_MODEL`, `EMBED_DIM` | embedding and its vector dimension |
| `EMBED_API_KEY` | optional, defaults to `LLM_API_KEY` |
| `RERANK_BASE_URL`, `RERANK_MODEL` | reranker: `POST {base}/rerank`, Cohere/Jina format; WeKnora requires one |
| `RERANK_API_KEY` | optional, defaults to `LLM_API_KEY` |
| `RERANK_SCORE_SCALE` | WeKnora's `score_scale`, default `probability` |
| `LLM_PROVIDER`, `EMBED_PROVIDER`, `RERANK_PROVIDER` | WeKnora provider, default `generic` |
| `MODEL_STANDIN_URL` | where the stand-ins listen, default `http://127.0.0.1:8090/v1` |

A role with neither `*_BASE_URL` nor `*_MODEL` set uses the local stand-in: `fake-llm` (or Claude,
`CHAT_STANDIN=claude`), `fake-embedding` with dimension 256, `fake-rerank`. Set both to replace it.
The roles are independent. An endpoint on a private host name or address must be in WeKnora's
`SSRF_WHITELIST`; the demo script adds the hosts of the three `*_BASE_URL`.

## When you change a model

- **Chat or rerank:** run `stop`, then `start` and `serve`. Nothing is re-ingested.
- **Embedding** (model, dimension, or different weights or server settings under the same name):
  every stored vector is wrong. Run `stop`, delete the data folder (or use a new `DATA_DIR`), then
  `start`, `ingest` and `serve`. Bootstrap refuses a changed model name or dimension, but it cannot
  see different weights behind the same name.

## Example: own GPUs (NOT TESTED)

No GPU server exists yet, so none of this has been run. Model names and server flags are a starting
point; check them against the server version you install.

```bash
# vLLM, one server per role
vllm serve Qwen/Qwen3-32B --port 8001 --enable-auto-tool-choice --tool-call-parser hermes
# or: vllm serve mistralai/Mistral-Small-3.2-24B-Instruct-2506 --port 8001 \
#       --tokenizer-mode mistral --enable-auto-tool-choice --tool-call-parser mistral
vllm serve BAAI/bge-m3 --port 8002
vllm serve BAAI/bge-reranker-v2-m3 --port 8003

# or llama.cpp with GGUF files
llama-server -m CHAT.gguf --jinja --port 8001
llama-server -m EMBEDDING.gguf --embeddings --port 8002
llama-server -m RERANKER.gguf --reranking --port 8003
```

```bash
export LLM_BASE_URL=http://gpu-host:8001/v1 LLM_MODEL=Qwen/Qwen3-32B
export EMBED_BASE_URL=http://gpu-host:8002/v1 EMBED_MODEL=BAAI/bge-m3 EMBED_DIM=1024
export RERANK_BASE_URL=http://gpu-host:8003/v1 RERANK_MODEL=BAAI/bge-reranker-v2-m3
```

A server's model name must equal `*_MODEL`. Slow models may also need a higher `TURN_TIMEOUT_S` and
`UPSTREAM_STREAM_IDLE_S`.
