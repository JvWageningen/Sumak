# Changelog

## 2026-12-27

- Deployment hardening: `python:3.12.14-slim` pinned, container HEALTHCHECK and `EXPOSE 18791` added, `DATA` explicit in `compose.yaml`/`.env.example`. SQLite now uses WAL journal mode; `seeds.json` resolved relative to the module file; `wait_for_pc` treats an HTTP response from the local model server as awake (no spurious wake retries / misleading 502) and a bad `WOL_MAC`/`WOL_BROADCAST` fails fast instead of stalling 210 s; `market.catalog` treats a deleted price cache as stale instead of raising 500.
- NAS container rebuilt from the committed image (previously hot-patched files only, lost on recreate), same env, volume and host-network config; old container kept stopped as rollback.
- Verified: `python -m unittest tests` (37 tests), `node quantities.test.cjs`, HEALTHCHECK probe against live/dead ports.

## 2026-12-25

- Added `Component` category for sauces, spice mixes, doughs, marinades and other preparations not served as a dish themselves (recipe validation, LLM import schema/prompt, and the library filter). Existing NAS recipes reclassified: Chole Masala Powder, Jus maken, Fermented Hot Sauce and the easy hot sauce.
- Step amounts: `measuredStep` now parses fraction amounts (`3/4`, `1 1/2`) and English measure words (`tablespoons`, `teaspoons`, `cups`) in legacy steps, so scaled amounts render as clean metric values instead of raw source text.
- NAS data: translated the remaining English recipes to Dutch and normalized imperial amounts to metric via the local Glimmer model, saving through `/api/change` (revisions preserved).
- Verified: `node quantities.test.cjs`, `python -m unittest tests` (33 tests), live `/api/state` category/unit audit.

## 2026-12-24

- LLM models are selectable per profile for every provider. `/api/models?provider=<name>` discovers models from that provider's `/models` endpoint (with the stored or environment key); the settings dialog now populates the model list for cloud providers too, not only local.
- Default local model is now `muse-glimmer-1.5-30b-96k` (`MODEL` in `server.py`, `compose.yaml`, `.env.example`).
- Added ZAI provider for the GLM Coding Plan: `https://api.z.ai/api/coding/paas/v4`, default model `glm-5.3`, key from `ZAI_API_KEY` or the AI settings. ZAI uses the OpenAI-compatible `json_object` format (no local-only `json_schema`/`temperature`).
- Verified: `python -m unittest tests` (33 tests), `node quantities.test.cjs`, live container `/api/settings` and `/api/models?provider=local`.
- Note: the `ZAI_API_KEY` present in the shell environment at deploy time returned 401 from the coding-plan API, so ZAI discovery/chat could not be live-verified; the wiring is covered by mocked tests. Replace the key in the deployment `.env` and restart.
