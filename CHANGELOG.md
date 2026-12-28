# Changelog

## Unreleased

- Per-recipe nutrition breakdown view: a "Voeding" button in the recipe detail opens the build-up of the estimate per ingredient (grams, values per 100 g, contribution, source: manual/table/category estimate), with live totals. Grams and per-100 g values are editable; corrections are stored on the recipe (`nutrition` field), used by the estimate, survive later recipe edits, and can be reset. Covered by `nutrition.breakdown` / `nutrition.validate`, `GET /api/nutrition/<id>` and `POST /api/change` op `nutrition`.
- Added local verification and a review checklist (template adoption).

## 2026-12-27 (nutrition fallback)

- Nutrition estimates now fall back to category profiles (oils, dairy, meat, fish, legumes, grains, vegetables, fruit, nuts, sauces, drinks, spices) for ingredients missing from the direct table, with density and per-piece defaults; response adds `direct` and `approximate` alongside `covered`. `unknown` now only lists ingredients that cannot be weighed or classified. All seed recipes reach 100% coverage.

## 2026-12-27 (features)

- Nutrition estimates (`nutrition.py`) and dietary classification (`dietary.py`) computed per recipe and shown in detail view, share pages and the library filter (Vegetarisch/Vegan/Glutenvrij/Lactosevrij/Pittig). Estimates are labelled as such with coverage; no allergy guarantee.
- Pantry search (`pantry.py`, `POST /api/pantry`): "Wat kan ik koken?" ranks recipes by ingredients already at home.
- Import by URL (`discover.read_url`, draft `mode: url`): fetches only public https pages (private/loopback hosts and redirects rejected, size/time capped) and parses embedded Schema.org Recipe JSON-LD.
- Backup export/import (`GET /api/export`, `POST /api/import`): full library round-trip with duplicate detection on normalized title + source, per-recipe error reporting.
- Public share pages (`POST /api/share`, `GET /s/<token>`): single-recipe read-only pages, no login.
- Cost estimate (`POST /api/cost`): reuses the market catalog/pricing, returns 503 when offline.
- Server-side cook progress (`cook_states` table, `POST /api/cook-state`): position/portion persisted per user and recipe, restored on another device; localStorage remains a fallback.
- "Recent gekookt" row in the library; print stylesheet for recipes.
- Fixed two module-shadowing bugs found by the new tests: `kitchen.pantry` overwrote the `pantry` module, and a local `nutrition` variable shadowed the module in `share_page`.
- Verified: `python -m unittest tests` (45 tests, 8 new), `node quantities.test.cjs`, JS syntax checks, `py_compile`.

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
