---
name: slide-image-deck
description: Create one consistent 16:9 presentation slide image on request, or a full image-based PPTX when explicitly requested. Ground slide content in the user's documents, lock the page number, theory framework and visual style, and make exactly one user-facing image per requested single-slide turn.
---

# Slide Image Deck · v2.0 (single-slide-safe)

Create visually consistent, source-grounded slide images. The **requested output count and format are hard constraints**, not suggestions. A request for “第 N 页的图” means **one slide, one user-visible image, no PPTX/PNG link, and no contact sheet** unless the user separately requests files.

## 0. Output mode: decide before doing anything else

| User intent | Mode | What to produce | What NOT to produce |
| --- | --- | --- | --- |
| “继续第 13 页的图 / 先做一页 / 只看效果” | `single-inline` | Exactly ONE 16:9 image shown directly in the conversation | Other slides, multiple variants, a collage, an unrequested PNG download link/PPTX/contact sheet |
| “做三种封面给我选” | `variants` | Exactly the requested number of **separate** images | Extra variants or an invented final choice |
| “做整套 PPT / 打包 PPTX” | `full-deck` | Requested pages; PPTX if requested; optional preview/contact sheet only if useful or requested | Implicitly changing the requested page count |
| “给我PNG文件 / 打包下载” | `files` | Explicitly requested image files | Claiming PNG files are the only way to view images inline |

**High-priority count rule:** one requested page = one page in the artwork = one image-generation output = one visible final image. `n=1` (or omit `n`). Do not use phrases such as “two slides,” “page 7 and 8,” “pair of slides,” “comparison of pages,” or “stacked slide examples” in a single-page generation prompt. Do not continue to the next slide without a new user request.

**Tool visibility constraint:** calls to the native image-generation tool can be visible as soon as they run. Multiple retries therefore cause multiple visible images even if you later call only one “final.” Do **not** make automatic repeated image-generation calls in the same single-slide turn. Preflight carefully and generate **once**. If it is wrong, explicitly describe the discrepancy; do not silently generate another visible candidate in the same turn. If repairing is feasible without another native generation, use deterministic text/layout editing and display only the finished image. Do not claim all intermediate tool outputs can be hidden or erased.

**Image vs file distinction:** an inline generated image may be backed by a PNG internally; the user usually wants the **visual rendered in chat**, not a file link. Never attach a link or file-card just because the image has a `.png` path. A link is only for an explicit download request.

## 1. Required preflight before any image-generation call

Create an internal per-page brief using `examples/slide_brief.example.json` as a guide, and for technical verification optionally save it as JSON and run `scripts/validate_slide_brief.py`.

1. **Lock the source and exact scope.** Read the actual user-provided resume/report/thesis (especially the corresponding chapter/subsections) and any confirmed prior page. Label which facts come from source; do not invent assertions, metrics, interview results, prices, company photographs, dates or brand marks. If the user provides an updated file, use the active specified version, not an older remembered one.
2. **Lock the presentation outline.** Record the deck's confirmed total, requested slide number, exact on-slide title, source section(s), and what the previous page covered. Preserve the actual thesis section number and theory framework; **slide number and document section number are distinct**. Never silently make up headings such as “4.4” when the source's section is “5.1”, and never substitute STP/7Ps for a source's 4Ps.
3. **Lock the facts and terms.** Extract 3–8 supported, short ideas (fewer if there is much text). Specify forbidden terms and unsupported details (e.g., `7Ps`, `STP`, invented price tags). Do not turn proposals into completed outcomes or turn tentative plans into observed data.
4. **Lock the visual design.** Prefer the user's **last approved slide image** as the visual reference. Define palette (HEX), font family or typographic characteristics, size hierarchy, title location, header/navigation state, page-number style, margins, card radius, icon style, footer waves, and decorative motif. A newly uploaded reference overrides this skill's default example. The picture at `assets/editorial-process-reference.png` is only an optional quality baseline and must never override user-established branding.
5. **Lock output and layout.** For `single-inline`, specify ONE complete 16:9 canvas, page N only, no thumbnails or extra frames, no non-user-requested artifacts. Choose a composition that suits the content rather than reflexively reproducing a previous diagram.
6. **Lock exact text when fidelity matters.** For titles, numeric findings, chapters, formulas, Chinese labels or dense academic text, use a deterministic renderer/source figure in the final composition, not solely the image model's character rendering. See §3 and bundled `scripts/render_exact_slide.py` for a text-accurate fallback.

**Preflight examples of errors to reject before calling a tool:** user requested page 15 but the prompt describes page 14; source uses 4Ps but the prompt says 7Ps; the prompt says “two slides” and “single slide” simultaneously; the title says “现状” but this page is about “问题/成因”; the prompt asserts customer or financial outcomes that are not in the source.

## 2. One-shot image-generation protocol (`single-inline`)

Use this structure for **one prompt only**:

> Create exactly ONE finished 16:9 horizontal slide, **not a deck, montage, contact sheet, split screen of pages, stacked slides, or variants**. It is page **{N} of {TOTAL}** in the presentation “{deck title}”. The slide heading is **exactly** “{source-grounded heading}”. Sections: {exact supported 3–8 points}. Required theory/framework: **{as source}**; explicitly exclude {forbidden theories}. Preserve the visual language of the last approved page: {reference and style lock}. Top navigation highlights {section}, and the footer page-number badge reads **第 N / TOTAL 页**. Use only the listed text and facts. Do not invent statistics, prices, company interiors, or extra slides. The final canvas contains just this page, edge to edge, with high-legibility Chinese typography.

If the image tool automatically uses prior conversation images as reference, identify the **last approved** image in your intent and avoid referencing known-bad experimental images. If a tool allows only one output, call it once. Never set `n>1` unless the user expressly asks for variants.

**No over-promising:** text-heavy image generation can still produce mistakes. If exact typography cannot be guaranteed, draw the typography deterministically or use an editable slide renderer. Visual previews alone are not grounds for inventing source facts.

## 3. Text and evidence accuracy: two production paths

**A. Image-first** — Use a native image generator when the slide is visually driven and has little crucial text. One request, one native image, after the preflight above.

**B. Exact-text-first** — Use this for Chinese academic slides with many labels, exact section numbers, technical frameworks, statistics, or tables. Construct the final **single** slide with programmatic text, shapes, and optional original source figures. Use `scripts/render_exact_slide.py` with a validated page brief to render a 16:9 slide. In this path the user still sees **a single finished image**, not source code or a download link. This fallback is an accurate render, not a promise that the image model itself drew every element.

For charts, tables and formulas, derive values from the source and render them programmatically; do not ask the image model to hallucinate exact plotted values. For figures from a paper, reuse the original when required and permitted; do not “redraw” figures from a text description and then pass them off as unchanged.

**No synthetic evidence imagery:** unless the user explicitly wants a conceptual illustration, do not depict a fabricated real storefront, company logo, price board, product list or customer testimonial as if photographed from the company. Generic illustrative spaces must be clearly non-evidentiary.

## 4. Final acceptance gate (MUST pass, otherwise do not label it final)

Check the **result itself**, not just the prompt. `scripts/validate_slide_image.py` checks dimensions, image count in the stage folder and technical format; manual visual review remains mandatory because pixel checks cannot verify Chinese text meaning.

- **SINGLE:** one canvas, one slide, no second page or collage, no unrequested variants; page `N` is the requested page.
- **SOURCE:** slide title matches the source section; terms, framework, claims, data and citations remain faithful. Proposals are not presented as measured results.
- **STYLE:** compare against the user-approved page at presentation size: font character/weight, navy headings, teal panels, navigation alignment, bottom wave and page-number badge. Check variations are deliberate, not accidental redesigns.
- **TEXT:** every Chinese character and numeral is readable, with no invented filler, garbling, wrong chapter, overlapping labels or clipped text. Do not rely on OCR to claim correctness; inspect visually or keep the deterministic text as the source of truth.
- **OUTPUT:** `single-inline` ends with one visually displayed image and minimal commentary. **Do not** provide a PNG sandbox link/PPTX/contact sheet unless asked. If only an image file can be displayed in the interface, embed it inline rather than presenting a download CTA.

If the generated result fails a material content check: **do not tell the user to use it**. Explain the exact problem in one sentence and choose the deterministic repair path if available. In cases where a second native image-generation call would display another user-visible image, defer that retry to a separate explicit request instead of flooding the current turn.

## 5. Full-deck workflow (only when requested)

1. Agree on or infer a reasonable total page count from the user's instructions and the actual source, and prepare a grounded page register. Never confuse deck page numbers with source chapter numbering.
2. Validate each page brief before generating content. Use a shared visual lock and only vary composition intentionally.
3. Produce distinct individual 16:9 slide images; do not use a collage as a slide or one prompt for two pages.
4. Review each page and the contact sheet for source accuracy, layout quality and visual consistency. Programmatically render exact text when necessary.
5. Package pages into `.pptx` using `scripts/images_to_pptx.py` **only** when a PPTX is requested. `--expected-count` can reject missing/extra slides before packaging.
6. Deliver only the user-requested file types. If output is a flattened full-slide-image PPTX, explain that its text and elements are not individually editable.

## 6. Helpers & examples

- `examples/slide_brief.example.json`: single-page content lock + visual system; replace with source-grounded values and prohibited terminology before use.
- `scripts/validate_slide_brief.py`: catches framework drift (4Ps vs 7Ps/STP), missing source references, wrong page number, page-count inconsistencies, and unsupported multi-image output requests in one-page mode.
- `scripts/render_exact_slide.py`: pixel-accurate Chinese text/layout renderer for a single slide from a brief; supports a 2×2/1×4/2-column card grid, no image-gen tool calls.
- `scripts/validate_slide_image.py`: checks output aspect ratio, readable file, minimum size, and exactly one staged file when requested. A technical check **does not** replace manual content checking.
- `scripts/images_to_pptx.py`: packages a full image-based deck; see its `--help`. Do not run it for a single inline image unless the user explicitly wants a PPTX.
- `docs/quality-gates.md`: example failure modes, mitigations, and user-visible delivery rules.

### Example commands (only for supported local workflows)

```bash
python scripts/validate_slide_brief.py examples/slide_brief.example.json
python scripts/render_exact_slide.py examples/slide_brief.example.json --output /tmp/slide_12.png
python scripts/validate_slide_image.py /tmp/slide_12.png --slide 12 --total 16
# Only if the user requests the PPTX:
python scripts/images_to_pptx.py /path/to/slides --output /path/to/deck.pptx --expected-count 16
```

## 7. Default visual reference and portability

The provided `assets/editorial-process-reference.png` demonstrates layout quality only. Extract typography, visual hierarchy, contrast, alignment and compositional ideas; do not import its specific claims or imagery. **Do not treat it as a universal theme**. Maintain the theme from a user's approved slides. Fonts must be discovered on the current machine; never distribute font files in the skill archive. When exact font is missing, choose a visually close available Chinese font and state the substitution if font fidelity is material.

## 8. Non-negotiable rules (quick self-check)

**One requested page → one image. Source text beats the image model. 4Ps stays 4Ps. Approved style stays approved. Do not expose multiple trial images. Do not turn an inline-image request into PNG download delivery. No unasked PPTX.**
