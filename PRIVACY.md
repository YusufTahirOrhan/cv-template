# Privacy

This repository contains only blank profile files and fictional examples. Do not commit personal source documents, generated application outputs, caches, temporary renders, or draft exports.

The privacy scanner checks text files, PDF metadata/text/link annotations, and ZIP members for contact patterns, social profile URLs, student or identity-like numbers, absolute user paths, and a hashed export denylist. Hashes let an export detect known private source values without distributing their plaintext.

`candidate@example.com`, `Example Candidate`, `Example Company`, `Example University`, `Example Project`, and `https://example.com` are intentional fictional fixtures.

Before sharing:

1. Run tests and all PDF checks.
2. Run `python scripts/privacy_scan.py .`.
3. Create the ZIP without `.git`, caches, outputs, or temporary files.
4. Run the scanner against the ZIP itself.
5. Inspect PDF metadata and annotations manually if the source set contained sensitive material.

