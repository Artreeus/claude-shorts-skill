## Summary
-

## Verification Checklist
- [ ] `python minimal-shorts/scripts/doctor.py` passes
- [ ] `python minimal-shorts/scripts/validate.py --assets --strict` passes (24 WAVs, 194 frames, gallery sync)
- [ ] `python -m unittest discover -s tests -v` (or `pytest -v`) passes including E2E render test
- [ ] Documentation (`SKILL.md` / `references/`) updated if schemas or CLI flags changed
