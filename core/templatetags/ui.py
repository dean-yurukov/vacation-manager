"""Small presentation helpers for the templates."""

from django import template

register = template.Library()

AVATAR_TONES = 6


@register.filter
def avatar_tone(person):
    """A stable colour slot (0-5) for a person's initials avatar."""
    return (getattr(person, "pk", None) or 0) % AVATAR_TONES
