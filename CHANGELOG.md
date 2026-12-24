# Changelog

## 2026-12-24

- LLM models are selectable per profile for every provider. `/api/models?provider=<name>` discovers models from that provider's `/models` endpoint (with the stored or environment key); the settings dialog now populates the model list for cloud providers too, not only local.
- Default local model is now `muse-glimmer-1.5-30b-96k` (`MODEL` in `server.py`, `compose.yaml`, `.env.example`).
- Added ZAI provider for the GLM Coding Plan: `https://api.z.ai/api/coding/paas/v4`, default model `glm-5.3`, key from `ZAI_API_KEY` or the AI settings. ZAI uses the OpenAI-compatible `json_object` format (no local-only `json_schema`/`temperature`).
- Verified: `python -m unittest tests` (33 tests), `node quantities.test.cjs`, live container `/api/settings` and `/api/models?provider=local`.
- Note: the `ZAI_API_KEY` present in the shell environment at deploy time returned 401 from the coding-plan API, so ZAI discovery/chat could not be live-verified; the wiring is covered by mocked tests. Replace the key in the deployment `.env` and restart.
