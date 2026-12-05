# Qwen4-35B-A3B Uncensored on Mac

Local setup for [AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF) on a 64 GB Apple Silicon Mac. The model weights are downloaded directly from Hugging Face and are excluded from this Git repository.

## Download

```sh
./download.sh
```

This downloads the `AD-IQ2_XS` quantization (~24.23 GB) and F16 image projector (~0.90 GB) with resume support and verifies each SHA-256 hash. It needs about 26 GB of free disk space. For a smaller model, the upstream `AD-IQ2_XXS` is ~23.14 GB; the choice of XS here prioritizes a little more quality on a 64 GB Mac.

## Run with Ollama

Use Ollama 0.40.21 or later. On this Mac the old desktop app listens on `11434`, while Ollama 0.40.21 runs on `11435` from `runtime/Ollama.app` (excluded from Git). Restart and chat with the exact runtime:

```sh
./start-local.sh
OLLAMA_HOST=127.0.0.1:11435 ./runtime/Ollama.app/Contents/Resources/ollama run qwen4-35b-a3b-uncensored '请用一句中文介绍你自己。'
```

For a fresh installation, put Ollama 0.40.21+ in `runtime/Ollama.app`, run `./download.sh`, start the service, then import with `OLLAMA_HOST=127.0.0.1:11435 ./runtime/Ollama.app/Contents/Resources/ollama create qwen4-35b-a3b-uncensored -f Modelfile`.

`ollama create` may add another copy of the weights to the Ollama model store; check available disk space first. The Modelfile sets `num_ctx` to 8192 to keep initial memory use moderate. Image support depends on the runtime's handling of the bundled projector; test it separately with a real image before relying on it.

## Run with llama.cpp

Use a recent llama.cpp build compatible with Qwen4, then start with the model and optional F16 vision projector:

```sh
llama-server -m ./Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf \
  --mmproj ./mmproj-Qwen4-35B-A3B-F16.gguf \
  --host 127.0.0.1 --port 8080 --jinja -c 8192
```

For the upstream 16 GB CPU PLE experiment, follow the [pinned llama.cpp revision and flags in its model card](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF#run-with-ple-on-ssd). That result was a limited Linux CPU test; it does not establish equal performance on a 16 GB Mac or under GPU offload.

## Credits and license

Weights by [AtomicChat](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF), based on [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B). The upstream model card marks the release Apache-2.0. The GGUF and projector are not mirrored here.
