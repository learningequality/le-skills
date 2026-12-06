# PRD Mode: Feature Issues from Raw Materials

**Auto-detect:** When a user provides unstructured materials (meeting notes, feedback docs, research, specs) and asks to create a feature issue, enter PRD mode before the normal workflow.

```dot
digraph prd_mode {
    "Raw materials provided?" [shape=diamond];
    "Normal workflow" [shape=box];
    "Extract into PRD sections" [shape=box];
    "Flag contradictions and gaps" [shape=box];
    "Interview: one question at a time" [shape=box];
    "All gaps resolved?" [shape=diamond];
    "Transition to section building (step 3)" [shape=box];

    "Raw materials provided?" -> "Normal workflow" [label="no"];
    "Raw materials provided?" -> "Extract into PRD sections" [label="yes"];
    "Extract into PRD sections" -> "Flag contradictions and gaps";
    "Flag contradictions and gaps" -> "Interview: one question at a time";
    "Interview: one question at a time" -> "All gaps resolved?" ;
    "All gaps resolved?" -> "Interview: one question at a time" [label="no"];
    "All gaps resolved?" -> "Transition to section building (step 3)" [label="yes"];
}
```

## Phase 1: Extraction

Parse all provided materials and organize findings into the feature template sections:
- **Requirements** (What problem? Why now?)
- **Outcomes** (measurable results)
- **Constraints** (budgets, deadlines, technical limits)
- **Dependencies** (blocks/blocked by)
- **Assumptions** (things treated as true without proof)
- **Risks** (what could derail this)
- **Timeline** (milestones, deadlines)
- **Out of Scope** (explicit exclusions)
- **Context** (relevant feedback, technical context, reference links)

Present a summary of what you extracted, organized by section. **Flag contradictions, gaps, and ambiguities explicitly.** Do not guess or infer when information conflicts or is missing.

## Phase 2: Interview

Clarify everything flagged in extraction, one question at a time:
- Contradictions found in source materials
- Missing required sections
- Unclear scope boundaries
- Unstated assumptions
- Unidentified risks

**One question at a time** unless user requests batch questions.

## Phase 3: Transition

Once extraction and interview are complete, enter the normal workflow at **step 3 (one section per message)**, pre-seeded with extracted content. Asking before drafting still applies — confirm each section with the user even though you have draft content from extraction.

## Writing Style for Feature Issues

When drafting feature issue sections (whether in PRD mode or not):

- **Terse bullet points** where the template's comment is silent; sentences where it asks for them
- **No hedging language** ("might", "could", "potentially")
- **Specific over general** — name concrete things
- **Quantify where possible** — numbers, thresholds, measurements
- **Internal working doc tone** — skip polish, prioritize clarity
