# Customization

Candidate facts belong in `profile/`; CV wording and ordering belong in job-specific `cv-data.json`. Do not hard-code candidate content in Typst.

Safe changes include margins within A4 readability limits, section spacing, label translations, and job-specific ordering in a copied template. Preserve one column, monochrome output, selectable text, 10 pt minimum body text, link labels, and ATS reading order.

Use `layout` in CV data:

```yaml
layout:
  mode: auto
  preferred_pages: 2
  show_summary: false
  show_second_page_header: false
  min_body_font_pt: 10
  show_academic_projects: true
  show_coursework: true
  show_languages: true
```

Do not edit `templates/canonical/` for a job. Use `new_application.py`, then edit only the copied Typst sources under that job.

