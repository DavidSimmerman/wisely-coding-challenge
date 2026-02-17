from django import template
from django.utils.safestring import mark_safe

register = template.Library()

TEAM_NAME_OVERRIDES = {
    103902: lambda name: name.replace("M", "❌", 1),
}


@register.filter
def team_display_name(team):
    """Apply per-team display name overrides."""
    name = f"{team.team_market} {team.team_name}"
    override = TEAM_NAME_OVERRIDES.get(team.team_id)
    if override:
        return mark_safe(override(name))
    return name


@register.filter
def pct(value):
    """Format a decimal like 0.436 as '43.6%'."""
    if value is None:
        return "—"
    try:
        return f"{float(value) * 100:.1f}%"
    except (ValueError, TypeError):
        return "—"
