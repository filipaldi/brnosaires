"""Remove the quotes the CMS puts around a front-matter value (issue #141).

Sveltia CMS quotes every value that holds ": ", for example
`title: 'Brunch milonga: Tango'`. Pelican reads Markdown metadata with
`markdown.extensions.meta`, which keeps the quotes as raw text. The quotes
then show in <title> and break the og:description attribute.

This plugin fixes the value once, when the content object is created.
It removes ONE pair of identical quotes (' or ") at both ends of a string.
Quotes inside a value stay. A value without a pair stays unchanged.
"""
from pelican import signals


def strip_pair(value):
    """Return the value without one matching pair of end quotes."""
    if (
        isinstance(value, str)
        and len(value) >= 2
        and value[0] in "'\""
        and value[-1] == value[0]
    ):
        return value[1:-1]
    return value


def _strip(content):
    metadata = getattr(content, "metadata", None)
    if not metadata:
        return
    for key, value in list(metadata.items()):
        fixed = strip_pair(value)
        if fixed is value:
            continue
        metadata[key] = fixed
        if getattr(content, key, None) == value:
            setattr(content, key, fixed)


def register():
    signals.content_object_init.connect(_strip)
