"""Test helpers of module 14."""
from __future__ import annotations

from .models import RetentionRule


def rule_for(entity_id: int, years: int, action: str) -> RetentionRule:
    """The rule of the retention schedule for (years, final action), created on first use."""
    rule, _ = RetentionRule.objects.get_or_create(
        entity_id=entity_id, code=f"R{years:02d}-{action[:3].upper()}",
        defaults={"title": f"{years} ans, {action}", "retention_years": years, "final_action": action})
    return rule
