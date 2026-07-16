# Tailoring policy

## Eligibility gate

A rendered fact must resolve to a canonical node with `verified: true`, `needs_confirmation: false`, and `approved_for_cv: true`. Reject nodes marked `superseded`, `duplicate`, or `exclude_from_cv`. Require `source_ids`. For measured claims, use `measurement.approved_wording` and retain `measurement.limitations`.

## Levels

- Minimal is the default. Preserve sections and breadth; reorder and lightly adapt truthful wording.
- Focused requires explicit user request. Shorten low-value content and emphasize relevant verified evidence.
- Specialized requires explicit user request. Create a separate variant; never overwrite the canonical CV.

## Approval gate

Create the job analysis, Markdown draft, and tailoring report first. Do not adapt Typst or generate a final PDF until the user approves the draft. Store the approved Markdown SHA-256 in `approval.json`; the build script must reject stale approval.

## Reporting

List unmatched requirements, partial matches, omitted low-priority content, wording changes, and any information still needing confirmation. Never hide gaps with keywords.

