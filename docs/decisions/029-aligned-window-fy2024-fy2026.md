# 029: Aligned LCA/USCIS window becomes FY2024 to FY2026

**Context.** The aligned window (the only valid denominator against USCIS) was FY2024 + FY2025,
and data-sources.md said "Exclude USCIS FY2026": the hub year was partial and adjudication lags
filing, so a partial year depresses every recent filer's ratio. The LCA FY2026 file was also a
single cumulative file ending March 2026, so `employer_behavior` kept a separate COMPLETE_FY.

**Decision.** Aligned window is FY2024 to FY2026. `USCIS_WINDOW_END` is 2026-09-30. COMPLETE_FY
equals the aligned window. The "Exclude USCIS FY2026" rule is retired. The window lives once, in
`pipeline/io.py` (`ALIGNED_FY`, `USCIS_WINDOW_END`); base, behavior, scored and qa import it.

**Evidence.** LCA FY2026 Q1 to Q4 quarter-scoped files are in `Data/LCA/` (downloaded 2026-11-18,
see data-sources.md). The USCIS hub export of 2026-11-18 covers through FY2026 Q4. Both sources
are complete for the same three fiscal years.

**Consequences.** Conversion ratios, hub absence and timing features change; Foundry snapshot
parity (decision 028) no longer holds on new inputs. `python -m pipeline.run --old` and
`python -m pipeline.parity --old` restore the FY2024 + FY2025 window and read `lca_fy2026`,
`uscis_fy2024`, `uscis_fy2025`, `lca_poc` from `out/old_inputs/`; parity --old prints 5 OK.
New mode reads `out/uscis_fy2026.csv`. Foundry transforms still use the old window until ported.
