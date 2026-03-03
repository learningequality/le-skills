# Example: Iterative Issue Building

Full dialogue showing the ask-first, draft-second workflow with template discovery:

```
Partner: "Create issue for user authentication"
You: [Discovers templates]
You: "Found these templates:
- bug_issue.md
- enhancement_issue.md
- epic_issue.md
- product_issue.md
- technical_task_issue.md

Which template should we use?"
Partner: "Enhancement"
You: [Fetches enhancement_issue.md, sees headers: Description, Context (optional), Acceptance Criteria, Additional Context (optional). Notes type: enhancement in frontmatter]
You: "Starting with Description. Before I draft:
- What authentication method are you adding? (OAuth, username/password, SSO?)
- What's the main problem this solves?
- Any specific providers or constraints?"

Partner: "OAuth with Google. Users currently can't log in at all."
You: "Got it. Based on that:

## Description
Add Google OAuth authentication to allow users to log in.

Does this capture it?"

Partner: "Yes, but mention we might add more providers later"
You: "Updated. Next is **Context** (optional). A few questions:
- What's the current state? (No auth at all, or basic auth exists?)
- Any technical constraints I should mention? (Framework, existing auth code?)

Or skip this section?"

Partner: "No auth currently. We're using Express."
You: "Based on that:

### Context
The application currently has no authentication system. Backend uses Express.

Include this, or skip?"

Partner: "Include it"
You: "Now Acceptance Criteria. What needs to be true for this to be done?
- What should users be able to do?
- Any specific behaviors around sessions, errors, etc.?
- Testing requirements?"

Partner: "Users log in with Google, sessions persist, handle errors gracefully, needs tests"
You: "Good start. A few things I want to pin down before I draft these:
- 'Handle errors gracefully' — what should happen when Google is unreachable
  vs when the user denies access? Different messages? Retry option?
- 'Sessions persist' — across browser restarts? Across devices?
- 'Needs tests' — unit tests on the auth flow, or integration tests against
  Google's sandbox?"

Partner: "Network errors show retry button, denied access shows explanation.
Persist across restarts only. Unit tests on token handling."
You: "Based on that:

## Acceptance Criteria
- [ ] Users can authenticate via Google OAuth
- [ ] Sessions persist across browser restarts (cookie/token-based)
- [ ] Network errors during OAuth display a retry button
- [ ] Denied access shows explanation of required permissions
- [ ] Unit tests cover token acquisition, refresh, and expiry

What am I missing?"

Partner: "That covers it."
You: "Next is **Additional Context** (optional):

Any links, related issues, or additional notes to include? Or skip?"

Partner: "Skip"
You: [Fetches labels]
You: "Here are available labels: backend, frontend, enhancement, tech-debt. Which apply?"
Partner: "backend, enhancement"
You: [Creates issue, then sets type]
You: "Issue created. Template specified type 'enhancement', setting it now..."
You: [Runs: gh-set-issue-type <issue-number> enhancement]
```
