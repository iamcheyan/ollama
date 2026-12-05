# Qwen4 local tuning and test log

Last measured: 2026-12-06. This is a reproducible snapshot from one Apple Silicon machine, not a general performance guarantee.

## Machine and model

- Mac: M1 Max, 64 GB unified memory.
- Model: `qwen4-35b-a3b-uncensored:latest`, AtomicChat AD-IQ2_XS GGUF (24,229,947,680 bytes) plus the F16 projector.
- Runtime: portable Ollama on `127.0.0.1:11435`; system Ollama on port 11434 is separate.
- Pi: local provider `ollama-local`; Cindy-hosted Pi provider `Ollama Local Qwen4`.
- Current selected default: 32,768 context tokens in the Ollama Modelfile, local Pi model catalog, and Cindy Pi model override. Pi output limit remains 2,048 tokens.
- Model metadata reports a 1,048,576-token architecture context. That is an architecture ceiling, not a tested or recommended setting for this Mac.

## Results

| Test | Context | Prompt tokens | Generated tokens | Generation speed | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Short Chinese answer, baseline | 16,384 | not recorded | 47 | 47.43 tok/s | Pass; cold load 2.31 s |
| Short Chinese answer, run 1 | 32,768 | not recorded | 63 | 46.39 tok/s | Pass; cold load 2.50 s |
| Short Chinese answer, run 2 | 32,768 | not recorded | 84 | 46.08 tok/s | Pass; warm |
| Short Chinese answer, run 3 | 32,768 | not recorded | 82 | 46.70 tok/s | Pass; warm |
| Marker recall stress test | 32,768 | 19,892 | 41 | 41.26 tok/s | Pass; recalled all 3 markers exactly; prompt evaluation 52.48 s |
| Short candidate check | 65,536 | 37 | 96 | 46.15 tok/s | API accepted context; response wandered because the prompt was vague and hit the 96-token output cap |
| Marker recall stress test | 65,536 | 19,892 | 41 | 40.47 tok/s | Pass; recalled all 3 markers exactly; prompt evaluation 55.84 s |
| Three-message recall check | 32,768 | 95 | 15 | 48.10 tok/s | Pass; recalled `KITE-4821` and port `11435` |
| Pi tool call | 32,768 | — | — | — | Pass; Pi called `bash` to print `TOOL_OK`, then returned `TOOL_OK` |

The three 32K short runs average **46.39 tok/s**. Compared with the single 16K sample, the measured difference is about 2%; that is within the noise expected from such a small sample. The 64K runs also worked, but did not improve short-generation speed or the same long-prompt task. For this workload, **32K is the practical default**: twice the old 16K window, with no meaningful short-response speed loss and enough room for a nearly 20K-token recall test. A 64K setting remains a viable manual experiment for sessions that need more history, but has not shown a quality or speed advantage here.

Ollama reported `context_length: 32768` for the 32K calls. During the 64K candidate call it reported `65536`; `size_vram` was about 12.1 GB at 32K and 12.3 GB at 64K. macOS `memory_pressure` reported 48% system-wide free before the candidate tests and 47% after. These are point-in-time readings and do not predict memory availability with other apps open.

## What the long-context test did

The test sent 600 numbered Chinese log entries (31,327 characters total), placing one unique marker at the start, one in the middle, and one at the end. The prompt evaluated to 19,892 tokens. At both 32K and 64K, the model returned all three markers in order and exactly. A separate three-message chat also recalled a test code and port. These checks test retrieval in the supplied context; they do not establish perfect recall for arbitrary real conversations or after Pi compaction.

## Known issues and fixes

### `llama-server returned invalid tool call arguments for "bash"`

An earlier Pi session returned HTTP 500 with `unexpected end of JSON input`. At the time, the server log showed the request at 7,991 / 8,192 context tokens. The session was at its old 8K limit, leaving almost no headroom for tool definitions and arguments. This makes truncation a plausible cause, but does not prove it was the only cause. We raised the configured window, started a fresh Pi session, and retested an actual `bash` tool call at 32K; it returned `TOOL_OK` successfully. If it recurs, capture the new session's context use and server log before assuming it has the same cause.

### Pi appeared to do nothing when started with `pi`

The shell resolved an obsolete `~/.pi/bin/pi` source-build wrapper whose target no longer existed. Pi CLI 1.7.0 was installed and the startup entry was repaired. `pi --version`, model listing, a text prompt, and the tool-call check then succeeded. This was a CLI startup problem, separate from Ollama inference.

### Bash returned `Command exited with code 6` during `curl`

The saved Pi session shows an external-network diagnostic where `curl` to several hosts failed with exit code 6 (could not resolve the host). At that time `en0` was inactive and the default route used `bridge100`. On the follow-up check, Wi-Fi was active, Hugging Face returned HTTP 200, and the local Ollama endpoint still returned version 0.40.21. This was a temporary network/DNS path failure reported as a Bash command error, not a broken Pi Bash tool or local model endpoint. If it returns, check the Mac's active network interface and DNS route.

The Ollama log also contains old warnings for a missing blob from the interrupted model cleanup earlier in setup. The model was recreated afterward; the current model tag loads, inference succeeds, and the service reports the expected 32K context. Those warnings are historical log entries.

### Old status bars still showed 8K

Pi sessions can keep the context limit they started with. Refresh the model list or open a new session after changing the provider/model context setting. The current selector reports `32.8K`.

### Ambiguous prompts can produce irrelevant or cut-off answers

The 64K candidate prompt asked whether the configuration was "normal" without naming a concrete task; the model began giving generic vLLM advice and hit the 96-token output cap. This was a prompt/output-limit issue, not a runtime error. Use a specific question and allow enough output tokens for the requested answer.

## Reproduce

The standard-library script calls Ollama's local `/api/generate` endpoint. It does not upload prompts or use an external service.

```sh
cd ~/ollama
python3 benchmark.py --contexts 16384 32768 65536 --runs 3 --long-recall
```

It prints one JSON record per run, including prompt evaluation time, generation speed, load time, and whether the three markers were recalled. The long-recall case takes about a minute per context on this Mac.

## Current configuration

```text
Ollama Modelfile: PARAMETER num_ctx 32768
Current loaded Ollama slot: context_length 32768
Pi contextWindow: 32768
Pi maxTokens: 2048
Pi reasoning: off
Pi input modalities: text only
Ollama endpoint: http://127.0.0.1:11435
```

`benchmark.py` compares request-level `num_ctx` values without changing the saved default. Re-importing the model with the Modelfile changes the Ollama default; update Pi's model context override separately and open a fresh session.
