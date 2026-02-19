"""Tests for responding-to-pr-reviews skill content."""

from pathlib import Path

SKILL_PATH = Path(__file__).resolve().parents[2] / "skills" / "responding-to-pr-reviews" / "SKILL.md"


def _read_skill():
    return SKILL_PATH.read_text()


# --- Phase 1: Correct reply endpoint ---


class TestReplyEndpoint:
    """Verify the skill instructs using the correct reply API endpoint."""

    def test_correct_reply_endpoint_documented(self):
        content = _read_skill()
        assert "pulls/{pr}/comments/{comment_id}/replies" in content

    def test_warns_against_review_event_for_replies(self):
        content = _read_skill()
        # Should warn against using pulls/{pr}/reviews for replies
        assert "Do NOT" in content or "do not" in content.lower()
        assert "pulls/{pr}/reviews" in content

    def test_red_flag_for_review_event_replies(self):
        content = _read_skill()
        red_flags_section = content.split("## Red Flags")[1].split("## ")[0]
        assert "reviews" in red_flags_section.lower()
        assert "replies" in red_flags_section.lower() or "reply" in red_flags_section.lower()

    def test_common_mistakes_table_has_reply_entry(self):
        content = _read_skill()
        mistakes_section = content.split("## Common Mistakes")[1]
        assert "comment_id" in mistakes_section or "replies" in mistakes_section


# --- Phase 2: Revision summary ---


class TestRevisionSummary:
    """Verify the skill includes revision summary instructions."""

    def test_revision_summary_phase_exists(self):
        content = _read_skill()
        assert "Post Revision Summary" in content or "Revision Summary" in content

    def test_template_has_blocking_section(self):
        content = _read_skill()
        assert "Blocking" in content and "fixed" in content.lower()

    def test_template_has_suggestions_section(self):
        content = _read_skill()
        assert "Suggestions addressed" in content or "suggestions addressed" in content

    def test_template_has_declined_section(self):
        content = _read_skill()
        assert "Declined" in content and "reasoning" in content.lower()

    def test_template_references_commit_shas(self):
        content = _read_skill()
        # Get Phase 7 section — find next top-level heading (## Red Flags)
        phase7_start = content.index("## Phase 7")
        phase7_end = content.index("## Red Flags")
        phase7 = content[phase7_start:phase7_end]
        assert "sha" in phase7.lower()

    def test_uses_gh_pr_comment(self):
        content = _read_skill()
        phase7 = content.split("## Phase 7")[1].split("\n## ")[0]
        assert "gh pr comment" in phase7

    def test_threshold_for_posting_summary(self):
        content = _read_skill()
        phase7 = content.split("## Phase 7")[1].split("\n## ")[0]
        assert "2" in phase7 or "single" in phase7.lower()

    def test_workflow_diagram_includes_summary_step(self):
        content = _read_skill()
        diagram_section = content.split("```dot")[1].split("```")[0]
        assert "revision summary" in diagram_section.lower() or "summary" in diagram_section.lower()
