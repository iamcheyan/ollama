# Qwen4-35B-A3B Uncensored on Mac

Setup and tuning notes for running [AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF) on a 64 GB Apple Silicon Mac, with Ollama and Pi.

The current tested default is **32K context**. Results and known issues are in [BENCHMARKS.md](BENCHMARKS.md); a repeatable local benchmark is in [benchmark.py](benchmark.py).

| Component | File | Size | In Git? |
| --- | --- | --- | --- |
| Main model (AD-IQ2_XS) | `Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf` | ~24.23 GB | no |
| F16 vision projector | `mmproj-Qwen4-35B-A3B-F16.gguf` | ~0.90 GB | no |
| Portable Ollama runtime | `runtime/Ollama.app` | — | no |
| Download script | `download.sh` | — | yes |
| Service startup script | `start-local.sh` | — | yes |
| Ollama import definition | `Modelfile` | — | yes |
| Benchmark script and results | `benchmark.py`, `BENCHMARKS.md` | — | yes |

## 1. Download the weights

```sh
./download.sh
```

Downloads the AD-IQ2_XS quantization (~24.23 GB) and the F16 image projector (~0.90 GB) straight from Hugging Face. It resumes interrupted transfers (`curl -C -`, 10 retries) and verifies each SHA-256 hash, exiting on mismatch. Needs about 26 GB of free disk space. The smaller upstream `AD-IQ2_XXS` (~23.14 GB) is an option; XS is chosen here to buy a little quality on a 64 GB Mac.

## 2. Install the portable runtime

Ollama 0.40.21 or later is required for Qwen4. On this Mac the system desktop app occupies `11434`, while the portable runtime from `runtime/Ollama.app` listens on `11435`, so the two coexist.

```sh
# one-time: unzip Ollama 0.40.21+ into runtime/
mkdir -p runtime && cp -R /path/to/Ollama.app runtime/
```

## 3. Start the service

```sh
./start-local.sh
```

The script exports `OLLAMA_HOST=127.0.0.1:11435`, starts `ollama serve` with `nohup` if the API is not answering yet (waits up to 30 s), appends logs to `server.log`, and prints the chat command. Re-running it is safe: a live service is detected and left untouched.

## 4. Import and chat

```sh
CLI=runtime/Ollama.app/Contents/Resources/ollama
OLLAMA_HOST=127.0.0.1:11435 "$CLI" create qwen4-35b-a3b-uncensored -f Modelfile
OLLAMA_HOST=127.0.0.1:11435 "$CLI" run  qwen4-35b-a3b-uncensored '请用一句中文介绍你自己。'
```

Notes:

- `ollama create` may copy the weights into the Ollama model store; check free disk space first.
- The Modelfile sets `num_ctx 32768`. Pi's model entry must also advertise a 32768-token context; start a new Pi session after changing the value.
- The current Pi entry is text-only. The F16 projector is present locally, but image input has not been validated through this Ollama/Pi setup.
- The machine-specific results are preliminary, not a guarantee for other Macs or workloads. See the benchmark notes before changing context size.

## Pi connection

The service is bound to loopback at `127.0.0.1:11435`. In Pi, configure an OpenAI-compatible custom provider with that base URL and the model ID `qwen4-35b-a3b-uncensored:latest`. Set its context window to `32768`; keep the selected model's output limit separate from the context window. The repository intentionally contains no API keys or machine credentials.

The interactive Pi selector should show about `32.8K` context. If it shows an older value, refresh the model list or start a new session. Old sessions can retain their original context limit.

## Alternative: llama.cpp

Use a recent llama.cpp build compatible with Qwen4, then start the model with the optional F16 vision projector:

```sh
llama-server -m ./Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf \
  --mmproj ./mmproj-Qwen4-35B-A3B-F16.gguf \
  --host 127.0.0.1 --port 8080 --jinja -c 8192
```

For the upstream 16 GB CPU PLE experiment, follow the pinned llama.cpp revision and flags in its [model card](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF#run-with-ple-on-ssd). That was a limited Linux CPU test; it does not establish equal performance on a 16 GB Mac or under GPU offload.

## Credits and license

Weights by [AtomicChat](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF), based on [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). The upstream model card marks the release Apache-2.0. The GGUF weights and projector are downloaded, not mirrored here.
