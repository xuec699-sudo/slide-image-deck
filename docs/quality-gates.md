# Slide Image Deck v2 — Production & QC Gates

## A. One-slide user intent

When asked “继续做第 12 页的图”, the only valid output is one page-12 artwork visible in chat, not pages 11 and 12 stacked and not a download link. Do not generate variants unless the user asks for them. In image-generation tools that show results immediately, **every call can add a visible image**: repeat calls are not hidden. One-shot preflight is essential.

## B. Framework / title mistakes

- Source: chapter 4 uses **4Ps**. Reject `7Ps`, `STP`, invented `4.4` headings unless the material explicitly supports them.
- Source: section 4.2 is **problems**. Reject prompts that label it **current situation**, **marketing optimization**, or **causes**, even if the topic is related.
- Source: section 6 is **implementation safeguards**. Reject slide content that repeats the section-5 optimization wheel.
- Slide page is not thesis chapter. Page `15/16` can represent Chapter Six, not `5.2` by default.
- An image may hallucinate store signage or price boards; keep unverified photo-real evidence out of academic slides.

## C. Visual style drift

Carry over the approved page's actual style, not a generic keyword like “business style”. Compare title typeface and relative weight, top brand band, active navigation, teal hue, card corner shapes, icon line thickness, white margins and lower decorative waves. If the previous page is an unapproved draft, use the most recent approved reference instead.

## D. Technical / content check

`validate_slide_brief.py` validates structured intention, but **cannot know** if the source text is true. `validate_slide_image.py` checks image validity, size, ratio and staging count; it **cannot** reliably detect hallucinated Chinese characters or all collages. A human/visual reading pass is required before saying the page is accepted.

Recommended acceptance checklist:

- [ ] N and TOTAL are correct, ONE page only
- [ ] Title/section corresponds to the actual uploaded material
- [ ] Theory is exact (4Ps is never replaced by 7Ps)
- [ ] Every displayed fact, quote, amount, photograph and label is supported or openly illustrative
- [ ] No typos, strange Chinese characters, cutoffs or clashing typography
- [ ] Colors/fonts/header/footer match the user-approved slide
- [ ] No unrequested PNG/PPTX links, contact sheets, extra versions

## E. Failure protocol

If a visible generation is wrong, explicitly identify the defect and do not endorse the image. **Do not automatically submit a new image-gen call that creates another visible candidate in the same turn.** Either (a) repair exact text/layout programmatically and render only one final image, or (b) offer a corrected single image in a new turn. For exact Chinese bullet slides, use the deterministic renderer from the outset rather than asking the generative model to repeat text flawlessly.

## F. File delivery

- A raw `.png` path is an implementation detail, not a user request for a download link.
- Present one inline picture when the user wants “看看这一页的图”.
- When the user expressly asks for `PNG`, `PPTX`, or a zip, deliver the matching files and link them after verifying they exist.
- A full-slide image in a PPTX is not element-by-element editable; say so.
