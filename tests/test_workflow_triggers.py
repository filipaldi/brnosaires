"""GitHub runs a workflow only for the public site, never for internal work.

Tests and builds for internal work run on a local machine. Each guard here
reads the triggers of the workflow files and refuses a trigger that starts a
run for internal work (#158).

`tests.yml` starts for a pull request into `main` and for nothing else. In
every other workflow, a push trigger or a pull request trigger must name `main`
as its only branch. An exact name is stricter than a search for `release/*`:
no wildcard needs an interpretation, and a pull request into a work branch is
internal work too.

The files are parsed with PyYAML. Its absence is a failure, never a skip: a
skipped guard protects nothing.
"""
import glob
import os
import re
import unittest

import yaml

from tests import REPO_ROOT

WORKFLOWS = os.path.join(REPO_ROOT, ".github", "workflows")
TESTS = "tests.yml"

# GitHub accepts a `branches` filter on these events.
FILTERED = ("push", "pull_request", "pull_request_target")
# GitHub has no branch filter for these events. They start for every pull
# request, so no configuration makes them safe.
UNFILTERED = ("pull_request_review", "pull_request_review_comment")


def workflows():
    """The text of every workflow file, by file name."""
    texts = {}
    for extension in ("yml", "yaml"):
        for path in glob.glob(os.path.join(WORKFLOWS, f"*.{extension}")):
            with open(path, encoding="utf-8") as handle:
                texts[os.path.basename(path)] = handle.read()
    return texts


def triggers(text):
    """The events that start a workflow: a dict of event name to its options.

    YAML 1.1 reads a bare `on` as the boolean true, and a quoted "on" as text.
    The value is one event name, a list of names, or a mapping.
    """
    document = yaml.safe_load(text)
    value = document.get("on", document.get(True))
    if not value:
        raise AssertionError("the workflow has no `on` key with a trigger")
    if isinstance(value, str):
        value = [value]
    if isinstance(value, list):
        return {event: {} for event in value}
    return {event: options or {} for event, options in value.items()}


def problems(name, text):
    """Each trigger that breaks the rule, as one sentence per problem."""
    events = triggers(text)
    if name == TESTS:
        return tests_problems(events)

    found = []
    for event, options in events.items():
        if event in UNFILTERED:
            found.append(f"{name}: `{event}` starts for every pull request")
        elif event in FILTERED:
            branches = options.get("branches") or []
            if isinstance(branches, str):
                branches = [branches]
            others = [str(branch) for branch in branches if branch != "main"]
            if not branches:
                found.append(f"{name}: `{event}` has no `branches` filter")
            elif others:
                found.append(f"{name}: `{event}` names a branch other than "
                             f"`main`: {', '.join(others)}")
    return found


def tests_problems(events):
    found = [f"{TESTS}: starts on `{event}`"
             for event in events if event != "pull_request"]
    if "pull_request" not in events:
        found.append(f"{TESTS}: does not start on `pull_request`")
    elif events["pull_request"] != {"branches": ["main"]}:
        found.append(f"{TESTS}: `pull_request` must have `branches: [main]` "
                     f"only, it has {events['pull_request']}")
    return found


def with_triggers(text, block):
    """A copy of a workflow with its `on` block replaced by `block`."""
    copy, count = re.subn(r"^[\"']?on[\"']?:.*?(?=^[^\s#]|\Z)",
                          lambda match: block + "\n\n", text, flags=re.M | re.S)
    if count != 1:
        raise AssertionError(f"expected one `on` block, found {count}")
    return copy


class RealWorkflows(unittest.TestCase):
    """The files as they are in the repository."""

    def test_tests_yml_starts_only_for_a_pull_request_into_main(self):
        self.assertEqual(triggers(workflows()[TESTS]),
                         {"pull_request": {"branches": ["main"]}})

    def test_no_workflow_starts_for_internal_work(self):
        texts = workflows()
        self.assertIn(TESTS, texts)
        found = [problem for name in sorted(texts)
                 for problem in problems(name, texts[name])]
        self.assertEqual(found, [])


class ChangedCopies(unittest.TestCase):
    """The real files with other triggers, so each refusal is seen to work."""

    def assert_refused(self, name, block, problem):
        original = workflows()[name]
        copy = with_triggers(original, block)
        self.assertNotEqual(copy, original)
        self.assertEqual(problems(name, copy), [f"{name}: {problem}"])

    def assert_refused_everywhere(self, cases):
        """Run each case on every workflow except `tests.yml`."""
        names = sorted(set(workflows()) - {TESTS})
        self.assertTrue(names, "no workflow to copy")
        for name in names:
            for block, problem in cases:
                with self.subTest(workflow=name, on=block):
                    self.assert_refused(name, block, problem)

    def test_a_pull_request_trigger_that_matches_a_release_branch(self):
        other = "names a branch other than `main`: "
        self.assert_refused_everywhere([
            ("on:\n  pull_request:\n    branches: ['release/*']",
             "`pull_request` " + other + "release/*"),
            ("on:\n  pull_request:\n    branches: [main, release/0.2]",
             "`pull_request` " + other + "release/0.2"),
            ("on:\n  pull_request:\n    branches: release/0.2",
             "`pull_request` " + other + "release/0.2"),
            ("on:\n  pull_request:\n    branches: ['**']",
             "`pull_request` " + other + "**"),
            ("on:\n  pull_request:\n    branches: ['r*/0.[0-9]']",
             "`pull_request` " + other + "r*/0.[0-9]"),
            ("on:\n  pull_request_target:\n    branches: ['release/**']",
             "`pull_request_target` " + other + "release/**"),
        ])

    def test_a_pull_request_trigger_without_a_branch_filter(self):
        missing = "`pull_request` has no `branches` filter"
        self.assert_refused_everywhere([
            ("on: pull_request", missing),
            ("on: [workflow_dispatch, pull_request]", missing),
            ("on:\n  pull_request:", missing),
            ("'on':\n  pull_request:", missing),
            ("on:\n  pull_request:\n    types: [opened]", missing),
            ("on:\n  pull_request:\n    branches-ignore: [main]", missing),
            ("on:\n  pull_request_target:",
             "`pull_request_target` has no `branches` filter"),
        ])

    def test_a_pull_request_event_that_cannot_filter_branches(self):
        self.assert_refused_everywhere([
            (f"on:\n  {event}:\n    branches: [main]",
             f"`{event}` starts for every pull request")
            for event in UNFILTERED])

    def test_a_push_trigger_that_matches_another_branch(self):
        other = "`push` names a branch other than `main`: "
        self.assert_refused_everywhere([
            ("on:\n  push:\n    branches: [release/0.2]", other + "release/0.2"),
            ("on:\n  push:\n    branches: [main, 'fix/**']", other + "fix/**"),
            ("on:\n  push:\n    branches: ['main*']", other + "main*"),
            ("on:\n  push:\n    branches: ['**', '!main']", other + "**, !main"),
        ])

    def test_a_push_trigger_without_a_branch_filter(self):
        missing = "`push` has no `branches` filter"
        self.assert_refused_everywhere([
            ("on: push", missing),
            ("on: [push, workflow_dispatch]", missing),
            ("on:\n  push:", missing),
            ("on:\n  push:\n    paths: ['content/**']", missing),
            ("on:\n  push:\n    branches-ignore: [main]", missing),
        ])

    def test_tests_yml_with_an_additional_trigger(self):
        allowed = "on:\n  pull_request:\n    branches: [main]\n"
        for extra, event in [
                ("  workflow_dispatch:", "workflow_dispatch"),
                ("  push:\n    branches: [main]", "push"),
                ("  push:\n    branches: ['fix/**']", "push"),
                ("  schedule:\n    - cron: '0 6 * * *'", "schedule"),
                ("  pull_request_target:\n    branches: [main]",
                 "pull_request_target")]:
            with self.subTest(extra=extra):
                self.assert_refused(TESTS, allowed + extra,
                                    f"starts on `{event}`")

    def test_tests_yml_with_another_pull_request_filter(self):
        only = "`pull_request` must have `branches: [main]` only, it has "
        for block, options in [
                ("on: pull_request", "{}"),
                ("on:\n  pull_request:\n    branches: ['release/*']",
                 "{'branches': ['release/*']}"),
                ("on:\n  pull_request:\n    branches: [main, 'release/*']",
                 "{'branches': ['main', 'release/*']}"),
                ("on:\n  pull_request:\n    branches: [main]\n"
                 "    paths: ['tests/**']",
                 "{'branches': ['main'], 'paths': ['tests/**']}")]:
            with self.subTest(on=block):
                self.assert_refused(TESTS, block, only + options)

    def test_tests_yml_without_a_pull_request_trigger(self):
        copy = with_triggers(workflows()[TESTS], "on: [workflow_call]")
        self.assertEqual(problems(TESTS, copy), [
            f"{TESTS}: starts on `workflow_call`",
            f"{TESTS}: does not start on `pull_request`"])

    def test_triggers_for_the_public_site_pass(self):
        # The second block is how release.yml starts.
        for block in [
                "on: workflow_dispatch",
                "on:\n  push:\n    branches: [main]\n  workflow_dispatch:",
                "'on':\n  push:\n    branches: main",
                "on:\n  push:\n    branches: [main]\n"
                "  schedule:\n    - cron: '0 6,18 * * *'\n  workflow_dispatch:",
                "on:\n  workflow_run:\n    workflows: [Build and Deploy]\n"
                "    types: [completed]\n  workflow_dispatch:",
                "on:\n  pull_request:\n    branches: [main]"]:
            with self.subTest(on=block):
                copy = with_triggers(workflows()["deploy.yml"], block)
                self.assertEqual(problems("deploy.yml", copy), [])

    def test_tests_yml_for_a_pull_request_into_main_passes(self):
        copy = with_triggers(workflows()[TESTS],
                             "on:\n  pull_request:\n    branches: [main]")
        self.assertEqual(problems(TESTS, copy), [])

    def test_a_workflow_without_triggers_is_an_error(self):
        copy = with_triggers(workflows()["deploy.yml"], "on:")
        with self.assertRaisesRegex(AssertionError, "no `on` key"):
            problems("deploy.yml", copy)


if __name__ == "__main__":
    unittest.main()
