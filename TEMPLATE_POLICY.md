# Canonical Template Policy

`templates/canonical/tr/` and `templates/canonical/en/` are immutable starting points. Each contains the canonical Markdown draft, data-driven Typst source, localized labels, and a fictional visual reference PDF.

## Locked characteristics

- A4, one column, black and white, no photo
- selectable text and predictable extraction order
- serif candidate name and sans-serif body
- thin vertical rules and clear standard section headings
- body text at or above 10 pt
- labeled clickable links without printed raw social/repository URLs
- no repeated candidate name/title header on page two by default
- content grows to another page instead of excessive shrinking

## Allowed job changes

Minimal tailoring may reorder bullets and skills and make small verified terminology changes. Focused and Specialized tailoring require an explicit user request. Every level uses a job copy and preserves factual meaning, traceability, confidentiality, and the Markdown approval gate.

## Integrity

`new_application.py` records SHA-256 values for canonical files. `build_cv.py` refuses a job if its manifest no longer matches the current canonical baseline or if the approved Markdown hash is stale. Canonical files are never overwritten by a build.
