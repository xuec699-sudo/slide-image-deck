# Changelog

## v2.0 — Single-slide output / content fidelity upgrade

- Changed from full-deck-only behavior to explicit `single-inline`, `variants`, `full-deck`, and `files` modes.
- Added the hard rule: one requested page = one visible image; no automatic multi-call image-gen retries and no default PNG download links.
- Added a source-and-outline lock so chapter/slide numbers and 4Ps/7Ps/STP terminology cannot drift silently.
- Added visual lock based on the most recent **approved** reference image and detailed preflight/acceptance guidance.
- Added a source-aware `slide_brief.example.json`, a runnable preflight validator, a deterministic Chinese text/image renderer, and image technical validation.
- Added full-deck `--expected-count` gate and optional `--no-contact-sheet` switch for PPTX packaging.
- Added detailed failure protocol and practical limitations of visible native image-generation retries.

## v1.0 — Original source archive

- Generated all slides as images and packaged them into a PPTX.
- Included reference artwork and `images_to_pptx.py`.
