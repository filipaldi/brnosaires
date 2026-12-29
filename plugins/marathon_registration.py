"""Hide or show the marathon registration (issue #156).

`MARATHON_REGISTRATION` in pelicanconf.py is the one switch. The registration
URL and its text stay in the source files in both states.

- nav_from_docs drops the `cta` item of content/navigation/marathon.md.
- Text that needs the form stands between two markers, each on its own line:

      <!-- registration -->
      ...
      <!-- /registration -->

This plugin applies the markers to the HTML of each page and to the static
marathon/llms.txt. llm_ally reads the source files itself, so it calls
`apply_switch` for the Markdown mirrors.

The markers never reach the output. With the switch on, the output is the same
as if the source had no markers.
"""
import os
import re

from pelican import signals

SETTING = "MARATHON_REGISTRATION"
LLMS_TXT = os.path.join("marathon", "llms.txt")

# A marker takes the line break and the blank line after it.
_START = r"<!-- registration -->\n{0,2}"
_END = r"<!-- /registration -->\n{0,2}"
_MARKER_RE = re.compile(f"{_START}|{_END}")
_BLOCK_RE = re.compile(f"{_START}.*?{_END}", re.DOTALL)


def apply_switch(text, settings):
    """Remove the markers, and also the text between them when it is hidden."""
    if not text:
        return text
    if not settings.get(SETTING):
        text = _BLOCK_RE.sub("", text)
    return _MARKER_RE.sub("", text)


def _on_content(content):
    if getattr(content, "_content", None):
        content._content = apply_switch(content._content, content.settings)


def _on_finalized(pelican_obj):
    path = os.path.join(pelican_obj.settings["OUTPUT_PATH"], LLMS_TXT)
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(apply_switch(text, pelican_obj.settings))


def register():
    signals.content_object_init.connect(_on_content)
    signals.finalized.connect(_on_finalized)
