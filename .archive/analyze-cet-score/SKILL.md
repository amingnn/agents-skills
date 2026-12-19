---
name: analyze-cet-score
description: Analyze CET-4 and CET-6 score performance using the official NEEA norm percentile tables. Use when a user provides CET 四级 or 六级 scores and asks for national percentile, ranking position, performance interpretation, normal distribution chart, or a saved report; supports either listening/reading/writing-translation component scores plus total, or total score only.
---

# Analyze CET Score

## Overview

Use this skill to turn CET-4/CET-6 reported scores into a viewable percentile report. The report must use the official China Education Examinations Authority norm percentile tables, produce chart images, and save a document artifact for the user.

## Required Input

Ask for the missing item only when it cannot be inferred:

- Exam level: CET-4/四级 or CET-6/六级.
- Scores: either `total` only, or all three components: `listening`, `reading`, `writing_translation`.

If all three component scores are provided, compute total as their sum and output four rows: listening, reading, writing/translation, and total. If the user also provides a total score, use the provided total for the total row and mention any mismatch from the component sum.

## Workflow

1. Read `references/cet-norm-percentiles.md` only if you need to inspect the source table or explain the data provenance.
2. Run `scripts/cet_percentile_report.py` with `uv run`; do not use a separate Python environment.
3. Save the output to a user-visible folder, preferably a task-specific folder under the current workspace unless the user gives another path.
4. Return the generated report path and the key percentiles.

Example commands:

```bash
uv run /path/to/analyze-cet-score/scripts/cet_percentile_report.py --level cet4 --total 520 --output /path/to/output/cet4-520
```

```bash
uv run /path/to/analyze-cet-score/scripts/cet_percentile_report.py --level cet6 --listening 180 --reading 190 --writing-translation 160 --output /path/to/output/cet6-components
```

## Output Rules

- Generate both `report.md` and `report.html`; both should reference SVG charts in `charts/`.
- For component input, include four charted results: listening, reading, writing/translation, total.
- For total-only input, include only the total charted result.
- Percentiles are official-table based. For scores between table rows, report a linear interpolation estimate and preserve the official bracket.
- The normal distribution curve is a visualization fitted from the official percentile table points. Do not describe it as an official raw-score distribution.
- Explain percentiles as "优于常模群体中约 X% 的考生"; CET officially does not set a pass line.

## Bundled Resources

- `scripts/cet_percentile_report.py`: standard-library script that calculates percentiles, fits the normal curve, renders SVG charts, and writes Markdown/HTML reports.
- `references/cet-norm-percentiles.md`: concise copy of the official CET-4/CET-6 norm percentile tables and interpretation notes.
