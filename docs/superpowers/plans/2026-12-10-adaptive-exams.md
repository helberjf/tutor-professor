# Adaptive exams implementation plan

> **For agentic workers:** use subagent-driven-development for the bounded web task; execute the coupled backend tasks inline. Preserve unrelated local changes.

**Goal:** Offer an economical normal exam, an explicitly higher-token competition exam with full subject coverage and independent review, and new/error-focused practice generation.

**Architecture:** Preserve normal attempt routes without AI calls. Add a durable competition paper planned from subject sources and advanced in bounded, resumable generation steps; start attempts only from ready papers. Keep source excerpts and per-option explanations for post-exam feedback. Use existing AI configuration, authorization and generation locks.

**Tech stack:** FastAPI, SQLModel/Alembic, existing JSON AI provider, Next.js/React/Tailwind, Python unittest and existing web scripts.

## Task 1 — contracts and regression tests

- [x] Add tests in `scripts/test_exam_generation.py` for source coverage, weighted allocation, error prioritization, blind review and rejection of unsupported items.
- [x] Run with the existing project virtualenv; confirm missing functionality fails before implementing.
- [x] Add normal/competition schema contracts, durable `ExamPaper`, attempt mode/paper/duration fields and migration 0044.

## Task 2 — generation service

- [x] Add `apps/api/services/exam_question_generation_service.py`: deterministic coverage plan, bounded source inventory, error context and general generation using `PhraseGenerationService`.
- [x] Implement per-topic competition generation (at most five items), literal source support checks, five alternatives/one correct answer, per-option reasons and blind reviewer agreement. Retry rejected batches at most twice.
- [x] Run the new service tests and existing simulado tests.

## Task 3 — API and attempt lifecycle

- [x] In `main.py`, add generation route with exact-count validation and atomic persistence; isolate errors to completed attempts of the current exam/profile.
- [x] Add create/get/advance competition paper endpoints; persist each validated batch, status and actionable failure. Protect each advance with a generation lock and re-read the current state.
- [x] Add paper start route: ready paper only, fixed item set and saved duration, normal pool excluding competition-only items, answer keys only in finished review.
- [x] Extend overviews with mode-separated error history. Snapshot duration for normal attempts too. Add HTTP tests with mocked provider; assert normal start does not call AI, source isolation, failed review does not publish and resume is stable.

## Task 4 — web (delegated)

- [x] Add accessible normal/competition mode cards, visual medal/flame illustration, honest higher-token notice and explicit generate button.
- [x] Add reusable generation form for new/error-focused items on list and results; count/context fields, loading/errors/success.
- [x] Add competition dialog with coverage preview, sources, durable progress, resume/retry and ready-to-start action. Never generate AI merely by opening a selector.
- [x] Show mode and saved duration in runner/results, per-option feedback and mode-separated error history. Add English strings and focused UI tests.

## Task 5 — verification and review

- [x] Run new HTTP/service tests, existing exam-from-subject and simulado checks, migration idempotence checks, web typecheck, focused web tests and lint for touched files.
- [x] Review requirement coverage and code quality; fix material issues and rerun affected checks.
- [x] Report actual results and any limitations without making paid AI requests during verification.
