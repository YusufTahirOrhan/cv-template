# Onboarding

1. Add old CVs to `inputs/old-cvs/` without renaming or editing originals.
2. Add transcripts, reports, and other evidence to `inputs/supporting-documents/`.
3. Tell Codex: `Use $cv-tailor to inspect my source documents, create an unverified profile inventory, and ask up to 10 high-value questions.`
4. Codex records source lineage, extracts atomic claims, and marks them unverified by default.
5. Review `profile/conflicts-and-gaps.md` and answer `profile/questions-for-user.md`.
6. Codex records confirmed answers with sources and explicit CV-use approval.
7. Run `python scripts/validate_profile.py` until it passes.
8. Ask for a Turkish or English canonical Markdown draft.
9. Review the Markdown for factual accuracy, scope, dates, wording, confidentiality, and omissions.
10. Only after explicit approval, record the draft hash and run the Typst/PDF build.

The first round should ask no more than 10 questions. Unanswered items remain excluded from CV output.

