---
name: cv-tailor
description: Build, validate, translate, and tailor ATS-friendly Turkish or English Typst CVs from a verified candidate profile. Use when importing old CVs, creating a master profile, adapting a CV to a job description, or generating validated PDF outputs.
---

# CV Tailor

Treat `profile/` as the only source of career facts. Keep source documents read-only, preserve uncertainty, and never turn job-description wording into candidate experience.

## Load references

Read these files before drafting:

1. `references/ats-rules.md` for every CV.
2. `references/tailoring-policy.md` for canonical or job-specific work.
3. `references/writing-style-tr.md` for Turkish output.
4. `references/writing-style-en.md` for English output.

Also read root `AGENTS.md`, `TEMPLATE_POLICY.md`, and the relevant JSON schemas. Do not proceed past a validation failure.

## Choose the workflow

### Initial profile extraction

1. Inventory `inputs/old-cvs/` and `inputs/supporting-documents/` without modifying originals.
2. Record every source in `profile/sources.yaml`; treat a PDF and its source document in the same lineage as one source.
3. Extract atomic records and claims into the appropriate profile YAML with `verified: false`, `needs_confirmation: true`, and `approved_for_cv: false`.
4. Record conflicts in `profile/conflicts-and-gaps.md` and high-value questions in `profile/questions-for-user.md`.

### Missing-information interview

Ask at most 10 high-value questions per round. Prefer questions that unblock dates, role scope, technologies, outcomes, source lineage, or CV-use approval. Store answers in the canonical profile; do not treat chat wording as an exception to the status model.

### Profile validation

Run:

```bash
python scripts/validate_profile.py
```

Fix duplicate IDs, invalid states, missing sources, and measurement wording before drafting.

### Canonical CV generation

1. Select `templates/canonical/tr/` or `templates/canonical/en/`.
2. Create a Markdown draft from eligible profile facts.
3. Present the draft and wait for explicit approval.
4. Record the approved draft hash in the job workspace before building.

### Job-description analysis

Separate responsibilities, required skills, and preferred skills in `job-analysis.json`. Map each requirement to eligible profile IDs and mark unmatched requirements in the tailoring report.

### Tailoring modes

- Minimal: default; reorder bullets and skills and make small truthful terminology adjustments.
- Focused: only on explicit request; shorten low-priority bullets, emphasize relevant projects, and create verified wording variants.
- Specialized: only on explicit request; create a separate Backend/Platform, Systems/Embedded, Game/XR, AI Infrastructure, or Data/Analytics variant.

Never edit canonical templates. Run `python scripts/new_application.py <company-role> --language <tr|en>` and work only in the created job copy.

### Turkish-to-English adaptation

Adapt meaning into US English; do not translate literally. Preserve professional versus academic scope, tense, deployment status, seniority, and measurement limitations.

### Typst and PDF generation

After Markdown approval, run:

```bash
python scripts/build_cv.py --language tr --data jobs/<company-role>/cv-data.json --approved
```

The build must use the job's Typst copy and leave canonical sources unchanged.

### Claim traceability

Run `python scripts/validate_cv_claims.py <cv-data.json>`. Every rendered factual leaf needs an exact JSON pointer and an eligible profile record or claim ID. Only a target-role headline may use `origin: job_target`.

### PDF and privacy validation

Run in this order:

```bash
python scripts/validate_pdf.py outputs/<company-role>/cv.pdf --data jobs/<company-role>/cv-data.json
python scripts/check_links.py outputs/<company-role>/cv.pdf --data jobs/<company-role>/cv-data.json
python scripts/privacy_scan.py .
```

Render every PDF page and inspect legibility, clipping, overlap, section flow, page count, second-page header behavior, and Turkish characters. Do not release a PDF or ZIP with privacy findings.

