"""Test suite for the Brnos Aires build.

Plain `unittest`, no third-party runner, so it costs the project no new
dependency and runs anywhere Python does:

    python -m unittest discover -s tests -v

Importing this package puts `plugins/` and `scripts/` on `sys.path`, because
that is how Pelican loads the plugins at build time (PLUGIN_PATHS) and how the
scripts are invoked (as files, not as a package).
"""
import logging
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The plugins warn loudly by design; without a configured handler Python's
# lastResort handler prints every WARNING to stderr and drowns the test output.
# Installing a root handler at CRITICAL swallows them — and unlike
# logging.disable(), which is a global kill switch checked before anything
# else, it leaves assertLogs() able to capture the very warnings some tests
# assert on.
logging.basicConfig(level=logging.CRITICAL)

for _directory in ("", "plugins", "scripts"):
    _path = os.path.join(REPO_ROOT, _directory)
    if _path not in sys.path:
        sys.path.insert(0, _path)

# Imported by test modules purely for the side effect above; giving it a name
# makes that dependency explicit instead of relying on import order.
plugin_path = os.path.join(REPO_ROOT, "plugins")
script_path = os.path.join(REPO_ROOT, "scripts")

# The clock every build in this suite runs on, via BRNOSAIRES_NOW.
#
# `build_site()` builds the real content, so anything a test says about what is
# "upcoming" is really a statement about today's date. Left on the wall clock
# those assertions rot: the suite went red on 2026-08-21 because the last dated
# workshop of a lecturer used as a fixture had slipped into the past the day
# before. Nothing was broken; the test had simply outlived its content.
#
# Pinned, the built site is a function of the repo alone and stays that way.
# The date sits inside the content's active period, so the fixtures have both
# a lecturer with upcoming one-off dates and a running weekly class to find.
#
# Moving it is a deliberate act: it changes which events count as upcoming, and
# the fixtures in test_people_links.py are written against this value.
BUILD_CLOCK = "2026-08-01 12:00:00"

_BUILD = {}


def build_site(overrides=()):
    """Build the real site with publishconf.py into a private directory.

    `overrides` is a tuple of Pelican `SETTING=VALUE` strings (VALUE in JSON
    notation). Each different tuple gets its own build.

    Private, not the repo's `output/`: that one is whatever the last manual
    build left behind, and anything else running in the tree can be halfway
    through rewriting it. Built once per test session and reused.

    Returns the output path, or raises unittest.SkipTest if Pelican is not
    importable (so the pure-unit tests still run on a bare interpreter).
    """
    import subprocess
    import tempfile
    import unittest

    if overrides in _BUILD:
        return _BUILD[overrides]["path"]
    try:
        import pelican  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("pelican not installed")

    destination = tempfile.mkdtemp(prefix="brnosaires-build-")
    environment = dict(os.environ, PYTHONPATH=REPO_ROOT,
                       BRNOSAIRES_NOW=BUILD_CLOCK)
    command = [sys.executable, "-m", "pelican", "content",
               "-s", "publishconf.py", "-o", destination]
    if overrides:
        command += ["-e", *overrides]
    result = subprocess.run(
        command, cwd=REPO_ROOT, env=environment, capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError("pelican build failed:\n"
                             + result.stdout[-4000:] + result.stderr[-4000:])
    _BUILD[overrides] = {"path": destination,
                         "log": result.stdout + result.stderr}
    return destination


def build_log():
    build_site()
    return _BUILD[()]["log"]


def content_events():
    """Every published event in content/events, as the CMS left it.

    A list of dicts: `path`, `meta` (front matter, values as strings), `slug`
    (the address Pelican gives it) and `en` (True if an English twin exists).

    Tests that need a real event pick one from here by what it is, instead of
    naming it. An organiser deletes or renames an event in the CMS whenever
    they need to; a test that had typed that slug out went red although the
    site was right (a deleted course did exactly that in December 2026).
    """
    import glob
    import re
    from pelican.settings import DEFAULT_CONFIG
    from pelican.utils import slugify

    events = []
    pattern = os.path.join(REPO_ROOT, "content", "events", "**", "*.md")
    for path in sorted(glob.glob(pattern, recursive=True)):
        if path.endswith(".en.md"):
            continue
        with open(path, encoding="utf-8") as handle:
            match = re.match(r"---\n(.*?)\n---", handle.read(), re.S)
        if not match:
            continue
        meta = dict(re.findall(r"^([\w-]+):[ \t]*(.*?)[ \t]*$", match.group(1), re.M))
        if meta.get("lang", "cs") != "cs" or meta.get("status") in ("draft", "hidden"):
            continue
        # pelicanconf.py: SLUGIFY_SOURCE = "basename"
        slug = meta.get("slug") or slugify(
            os.path.splitext(os.path.basename(path))[0],
            regex_subs=DEFAULT_CONFIG["SLUG_REGEX_SUBSTITUTIONS"])
        events.append({"path": path, "meta": meta, "slug": slug,
                       "en": os.path.exists(path[:-3] + ".en.md")})
    return events
