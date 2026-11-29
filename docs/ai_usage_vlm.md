# AI usage log: VLM pipeline (member #3)

| Tool | What it was used for | Part of the project | Team member | How the output was checked |
|---|---|---|---|---|
| Claude Code | Implemented run_vlm_pipeline and run_vlm_pipeline_detailed (Gemini call via google-genai, temperature 0, MIME detection, token counting, reuse of build_prompt and extract_with_retry), VLM_PROVIDER / VLM_MODEL selection with an ollama stub, and the command-line self-test | app/vlm_pipeline/pipeline.py | Tuğba Gül | |
| Claude Code | Wrote unit tests with a mocked Gemini API (valid JSON, fenced JSON, retry, API exception, question, bad image, provider stub, token reading, missing key) | app/vlm_pipeline/tests/test_pipeline.py | Tuğba Gül | |
| Claude Code | Uncommented google-genai | requirements.txt | Tuğba Gül | |
| Claude Code | Listed the Gemini models available to the API key and changed the default VLM model to gemini-3.8-flash (same model as pipeline A) | app/vlm_pipeline/pipeline.py, app/vlm_pipeline/tests/test_pipeline.py | Tuğba Gül | |
| Claude Code | Found that the Gemini client had no request timeout (could wait forever); added a 90 s timeout and limited SDK retries to 3 attempts, plus a test | app/vlm_pipeline/pipeline.py, app/vlm_pipeline/tests/test_pipeline.py | Tuğba Gül | |
