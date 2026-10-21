# Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Full issue is more complete" | Iterative enables feedback. ONE section at a time. |
| "I'll write comprehensive issue based on skill" | Comprehensive ≠ all at once. Build section by section. |
| "I can draft something reasonable" | Your guess ≠ their intent. ASK first, draft second. |
| "Asking questions slows things down" | Rework from wrong assumptions is slower. Ask first. |
| "The context is obvious" | Make it explicit. Confirm your understanding. |
| "I'll draft and they can correct me" | Tempts blind acceptance. Ask first to surface their intent. |
| "I'll just list templates in text" | Use the multiple-choice tool (`AskUserQuestion`, `request_user_input`, `ask_user_question`, `ask_question`); only without one, numbered options in text. Always include custom option. |
| "Steps help developers" | Steps = prescriptive. Criteria let devs think. |
| "Proposed Implementation guides development" | Guidance = prescriptive. Forbidden section name. |
| "These are standard labels" | Always `gh label list`. Never invent. |
| "P1 and P2 might both apply" | Priority labels are mutually exclusive. Only ONE. |
| "Task lists create interactive checkboxes" | Checkboxes = to-do list, not issue relationships. Use scripts. |
| "Blockers section makes it visible" | GitHub UI shows relationships. Use `gh-add-blocked-by`. |
| "Dependencies section is normal practice" | Normal ≠ correct. Use scripts for relationships. |
| "I'll just inline the GraphQL" | Use the scripts. Don't improvise GraphQL. |
| "I'll convert the notes directly into sections" | Extract first, flag gaps, interview, THEN build sections. |
| "Prose is clearer than bullets" | The template's comment decides. Where it is silent, terse bullets. |
| "The template says a few sentences, but bullets are terser" | The comment sets the form. Sentences where it asks for sentences. |
| "This could potentially affect X" | No hedging. State it or don't. "Affects X" or remove it. |
| "I'll just summarize the notes" | Summarizing ≠ extracting. Organize into PRD sections, flag gaps. |
| "I need to check what templates exist" | `gh-list-issue-templates` is that check. Read its output; don't fetch templates another way or a second time. |
| "This repo might not have templates" | A non-empty `gh-list-issue-templates` list is final. An empty one is worth one check, once: `gh api repos/<owner>/<repo>/contents/.github/ISSUE_TEMPLATE`. |
| "The local filesystem has no .github/ISSUE_TEMPLATE" | `gh-list-issue-templates` reads GitHub, not the local filesystem. The working directory may differ from the target repo. |
| "These look like built-in/default templates" | They come from the target repo's GitHub API. They are real. |
| "Skip template check to save time" | Takes 5 seconds. Shows professionalism. |
| "This template fits best" | Show ALL templates. User decides which fits. |
| "This optional section isn't needed" | Ask about EVERY optional section. User decides. |
| "I'll skip this optional section to save time" | Never skip without asking. Always offer the choice. |
| "I built each section carefully, so the body is fine" | The checks are defined over the assembled whole. Per-section care cannot catch a fact duplicated across sections, one thing under two names, or a reference that only reads as vague beside a precise one. |
| "The gate will catch it at `gh issue create`" | It catches one check. The rest have no checker — they ship as you left them. |
| "A phrase like 'review-time vigilance' is just economical" | It is a label you coined standing where a fact goes. Say what happens, or give the number. |
