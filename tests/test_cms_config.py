"""The CMS options that decide whether an editor can write a broken file.

Every guard here exists because the editor produced a file the build could not
read, and none of them is visible in the CMS interface — the editor fills in a
form and Sveltia decides the rest. tests/test_front_matter.py catches the
resulting file; this catches the option that would produce it again.

Read as lines rather than parsed as YAML, like the other config checks in the
suite, so the tests keep needing nothing beyond the standard library.
"""
import os
import re
import unittest

from tests import REPO_ROOT

CONFIG = os.path.join(REPO_ROOT, "content", "extra", "admin", "config.yml")
DJS_TEAM = os.path.join(REPO_ROOT, "content", "pages", "marathon", "djs-team.md")


def lines():
    with open(CONFIG, encoding="utf-8") as handle:
        return handle.read().split("\n")


def field_blocks(name):
    """The lines of every `- name: <name>` field block in the config."""
    start = re.compile(rf"^(\s*)-\s*name:\s*{re.escape(name)}\s*$")
    for index, line in enumerate(lines()):
        match = start.match(line)
        if not match:
            continue
        indent = len(match.group(1))
        block = [line]
        for following in lines()[index + 1:]:
            if following.strip() and (len(following) - len(following.lstrip())) <= indent:
                break
            block.append(following)
        yield index + 1, block


class LanguageField(unittest.TestCase):
    """A hidden field carries one default for every locale.

    `default: cs` therefore wrote `lang: cs` into the English twin as well,
    both files counted as originals with the same slug, and the build stopped
    at FileOverwriteFailedError. `{{locale}}` is the documented way to make a
    hidden default differ per locale.
    """

    def test_every_lang_field_defaults_to_the_locale(self):
        blocks = list(field_blocks("lang"))
        self.assertTrue(blocks, "no lang field in the CMS config at all")
        bad = [f"config.yml:{number}" for number, block in blocks
               if not any(re.match(r"^\s*default:\s*'\{\{locale\}\}'\s*$", line)
                          for line in block)]
        self.assertEqual(bad, [], f"lang fields with a fixed default: {bad}")

    def test_every_lang_field_is_stored_per_locale(self):
        # Without this the English file keeps no `lang:` of its own, which is
        # the same collision by a different route.
        bad = [f"config.yml:{number}" for number, block in field_blocks("lang")
               if not any(re.match(r"^\s*i18n:\s*(true|translate)\s*$", line)
                          for line in block)]
        self.assertEqual(bad, [], f"lang fields not translated per locale: {bad}")


class Output(unittest.TestCase):
    """How Sveltia serialises a value decides whether Pelican can read it."""

    def test_yaml_lists_are_indented_four_spaces(self):
        # Markdown's meta extension continues a value on `^[ ]{4,}` only. At
        # the default 2 the parser stops at the first list item and every key
        # below it silently leaves the metadata for the page body.
        self.assertTrue(any(re.match(r"^\s*indent_size:\s*4\s*$", line)
                            for line in lines()),
                        "output.yaml.indent_size must be 4")

    def test_empty_optional_fields_are_omitted(self):
        # Otherwise an untouched optional field is written as `series: ''` and
        # Pelican, which does not unquote, hands the site the string `''`.
        self.assertTrue(any(re.match(r"^\s*omit_empty_optional_fields:\s*true\s*$", line)
                            for line in lines()),
                        "output.omit_empty_optional_fields must be true")


class Uploads(unittest.TestCase):
    """Where an uploaded image lands, and whether the site can find it again.

    Left to inherit the global setting, Sveltia put the file in a folder named
    after the entry and wrote `<slug>/<file>` into the front matter, which
    `colocated_images` does not recognise — the page linked an image that was
    never copied into the output. An absolute path has only one reading.
    """

    def test_every_collection_pins_an_absolute_media_folder(self):
        bad = []
        for line in lines():
            match = re.match(r"^\s{4}(media_folder|public_folder):\s*(\S+)\s*$", line)
            if match and not match.group(2).startswith("/"):
                bad.append(line.strip())
        self.assertEqual(bad, [], f"relative media paths: {bad}")

    def test_no_collection_leaves_the_media_folder_to_the_default(self):
        collections = [line for line in lines() if re.match(r"^  - name: \S+\s*$", line)]
        pinned = [line for line in lines() if re.match(r"^\s{4}media_folder:", line)]
        self.assertEqual(len(pinned), len(collections),
                         f"{len(collections)} collections, {len(pinned)} with a media folder")


class OneCollection(unittest.TestCase):
    """Everything with a date is an event; there is no second list of them."""

    def collections(self):
        return [re.match(r"^  - name: (\S+)", line).group(1)
                for line in lines() if re.match(r"^  - name: \S+\s*$", line)]

    def test_regular_lessons_are_not_a_collection_of_their_own(self):
        self.assertNotIn("classes", self.collections())

    def test_the_one_event_collection_holds_the_lot(self):
        self.assertIn("events", self.collections())
        folders = [line.strip() for line in lines()
                   if re.match(r"^    folder:\s*content/events", line)]
        self.assertEqual(folders, ["folder: content/events"])

    def test_the_editor_can_still_pick_out_the_regular_ones(self):
        filters = [line for line in lines() if "view_filters" in line or
                   re.match(r"^      - \{ label:", line)]
        self.assertTrue(any("recurrence" in line for line in filters),
                        "no way to list just the repeating entries")


class Place(unittest.TestCase):
    """Deterministic shape, open set.

    The venue list used to be twenty options frozen in this file, because the
    single `event-location` string had to keep the shape its comma parser
    expected. Three fields make the shape safe without a list, so the editor
    can name a place nobody has used before.
    """

    def test_the_frozen_venue_list_is_gone(self):
        self.assertEqual([line for line in lines() if "event-location" in line], [],
                         "event-location is split into venue/street/locality")

    def test_all_three_place_fields_are_offered_everywhere(self):
        for field in ("event-venue", "event-street", "event-locality"):
            with self.subTest(field):
                self.assertEqual(len(list(field_blocks(field))), 1,
                                 f"{field} is missing from the event collection")

    def test_no_place_field_is_a_closed_list(self):
        for field in ("event-venue", "event-street", "event-locality"):
            for number, block in field_blocks(field):
                with self.subTest(f"{field}:{number}"):
                    self.assertFalse(any(re.match(r"^\s*options:", line) for line in block),
                                     f"{field} is back on a fixed list of options")


class Slug(unittest.TestCase):
    """The URL is decided once, at creation, and never by hand.

    A slug typed into a form is a URL typed into a form: a diacritic or a
    capital makes an ugly address, and editing it later moves a page that is
    already linked from elsewhere. So nobody has to fill it in — it is optional
    and stands last, under the body, where it can be ignored. A new entry
    leaves it empty, the empty optional field is not written, and Pelican falls
    back to the filename (`SLUGIFY_SOURCE = "basename"`), which Sveltia writes
    once at creation from the collection's slug template and never rewrites
    when the title is corrected later.

    Filling it in still wins, and that is the escape hatch: someone who knows
    what they are doing sets the address by hand. The field also has to stay
    *declared* even though it is meant to be left blank — Sveltia writes only
    the fields a collection declares, so removing it would strip `slug:` from
    the 178 files that carry one the moment their author saves them, and every
    one of those pages would move.
    """

    def test_nobody_has_to_fill_the_slug_in(self):
        bad = [f"config.yml:{number}" for number, block in field_blocks("slug")
               if not any(re.match(r"^\s*required:\s*false\s*$", line) for line in block)]
        self.assertEqual(bad, [], f"slug is a required field: {bad}")

    def test_the_slug_cannot_be_a_web_address(self):
        # An editor typed the organiser's site, `www.dialogyvpohybu.cz`, into
        # it for two events. Both got the same URL and the build stopped at
        # FileOverwriteFailedError. The pattern still has to take capitals and
        # underscores, or the older hand-written slugs could not be saved.
        bad = [f"config.yml:{number}" for number, block in field_blocks("slug")
               if not any(re.match(r"^\s*pattern:\s*\['\^\[A-Za-z0-9_-\]\*\$'", line)
                          for line in block)]
        self.assertEqual(bad, [], f"slug fields without the address pattern: {bad}")

    def test_the_slug_stands_last_so_it_can_be_ignored(self):
        # Under the body, out of the path an editor takes through the form.
        collection = None
        last_field = {}
        for line in lines():
            match = re.match(r"^  - name: (\S+)\s*$", line)
            if match:
                collection = match.group(1)
                continue
            match = re.match(r"^      - \{?\s*name: ([\w-]+)", line)
            if match and collection:
                last_field[collection] = match.group(1)
        bad = [f"{name}: last field is {last_field.get(name)}"
               for name in ("events",) if last_field.get(name) != "slug"]
        self.assertEqual(bad, [], f"slug is not the last field: {bad}")

    def test_the_slug_field_is_still_declared_where_it_was(self):
        # Undeclared means erased on save. The events and pages collections
        # both carry files with a hand-written slug (178 and 70 of them), so
        # both have to keep declaring it.
        self.assertEqual(len(list(field_blocks("slug"))), 2,
                         "a collection stopped declaring slug; its files would lose theirs")

    def test_a_new_entry_gets_its_url_from_a_template(self):
        # Without one the filename is the bare title, and two milongas of the
        # same name in different months would claim one address.
        templates = [line for line in lines() if re.match(r"^    slug:\s*\S", line)]
        self.assertEqual(len(templates), 1, f"expected one slug template: {templates}")
        self.assertIn("event-start", templates[0],
                      "the template must include the date, or same-named events collide")

    def test_generated_slugs_are_ascii(self):
        # Otherwise the address reads /milonga-na-náplavce/ — the filenames in
        # the repo already look like that, they are just overridden today.
        self.assertTrue(any(re.match(r"^\s*encoding:\s*ascii\s*$", line) for line in lines()),
                        "slug.encoding must be ascii")
        self.assertTrue(any(re.match(r"^\s*clean_accents:\s*true\s*$", line) for line in lines()),
                        "slug.clean_accents must be true")


class Recurrence(unittest.TestCase):
    """One file with `recurrence:` becomes many pages, so its shape is load-bearing."""

    def block(self):
        blocks = list(field_blocks("recurrence"))
        self.assertEqual(len(blocks), 1, "expected one recurrence field")
        return blocks[0][1]

    def test_the_editor_picks_from_a_list_and_types_nothing(self):
        self.assertTrue(any(re.match(r"^\s*widget:\s*select\s*$", line)
                            for line in self.block()),
                        "recurrence is not a dropdown")

    def test_the_list_is_exactly_the_three_answers(self):
        values = [re.search(r"value:\s*('' |'')|value:\s*(\w+)", line)
                  for line in self.block() if "value:" in line]
        found = [(m.group(1) or m.group(2) or "").strip().strip("'")
                 for m in values if m]
        self.assertEqual(found, ["", "weekly", "monthly"])

    def test_nobody_writes_a_weekday(self):
        # The day is in `event-start`. Offering it again is the contradiction
        # `stolarna-tangomania.md` carried for months.
        for day in ("monday", "tuesday", "wednesday", "thursday",
                    "friday", "saturday", "sunday"):
            self.assertNotIn(day, "\n".join(self.block()).lower(),
                             f"the form still asks for a weekday ({day})")

    def test_the_end_of_a_series_is_a_date_picker(self):
        blocks = list(field_blocks("recurrence-until"))
        self.assertEqual(len(blocks), 1, "no end-of-series field")
        block = "\n".join(blocks[0][1])
        self.assertIn("widget: datetime", block)
        self.assertIn("format: YYYY-MM-DD", block)
        self.assertIn("required: false", block)


class OptionalPatterns(unittest.TestCase):
    """A pattern is checked even when the field is blank.

    So `required: false` plus a pattern that does not match the empty string
    is a field nobody can leave empty — the form refuses to save with a
    validation error under an untouched input. That is what happened to
    `event-url` and to `recurrence` on events: an ordinary milonga has neither,
    and could not be saved at all.
    """

    def optional_patterns(self):
        """(where, regex) for every field that has a pattern and is optional."""
        for name in ("event-url", "recurrence", "slug", "event-venue",
                     "event-street", "event-locality", "entry", "event-organiser"):
            for number, block in field_blocks(name):
                if not any(re.match(r"^\s*required:\s*false\s*$", line) for line in block):
                    continue
                for line in block:
                    match = re.match(r"^\s*pattern:\s*\['(.*?)',\s*'", line)
                    if match:
                        yield f"{name} (config.yml:{number})", match.group(1)

    def test_every_optional_pattern_accepts_an_empty_value(self):
        bad = [where for where, pattern in self.optional_patterns()
               if not re.match(pattern, "")]
        self.assertEqual(bad, [], f"optional fields that cannot be left blank: {bad}")


class ExternalLink(unittest.TestCase):
    """`event-url` is printed straight into an href."""

    def test_every_event_url_field_demands_a_scheme(self):
        # Asserted by behaviour, not by the literal regex: the pattern also has
        # to accept an empty value, and pinning its exact text made the two
        # requirements fight over one string.
        blocks = list(field_blocks("event-url"))
        self.assertTrue(blocks, "no event-url field in the CMS config at all")
        for number, block in blocks:
            with self.subTest(f"config.yml:{number}"):
                pattern = next((re.match(r"^\s*pattern:\s*\['(.*?)',\s*'", line).group(1)
                                for line in block
                                if re.match(r"^\s*pattern:\s*\['", line)), None)
                self.assertIsNotNone(pattern, "event-url accepts anything")
                self.assertIsNone(re.match(pattern, "www.studiostolarna.cz"),
                                  "a link without a scheme is accepted")
                self.assertIsNotNone(re.match(pattern, "https://www.studiostolarna.cz"))


if __name__ == "__main__":
    unittest.main()


class AuthorFromPeople(unittest.TestCase):

    def blocks(self):
        return [block for _number, block in field_blocks("author")]

    def test_no_author_is_a_typed_out_list_of_names(self):
        bad = ["\n".join(b) for b in self.blocks() if any("options:" in l for l in b)]
        self.assertEqual(bad, [], "an author field still carries a fixed list of names")

    def test_every_author_reads_the_people_collection(self):
        blocks = self.blocks()
        self.assertTrue(blocks, "no author field in the CMS config at all")
        for block in blocks:
            text = "\n".join(block)
            self.assertIn("widget: relation", text)
            self.assertIn("collection: people", text)
            self.assertIn("value_field: title", text)

    def test_every_relation_on_people_searches_the_same_way(self):
        blocks = [b for _n, b in field_blocks("author")] + \
                 [b for _n, b in field_blocks("instructor_slugs")]
        bad = ["\n".join(b)[:60] for b in blocks
               if not any(re.match(r"^\s*dropdown_threshold:\s*1\s*$", l) for l in b)]
        self.assertEqual(bad, [], f"a people relation falls back to checkboxes: {bad}")

    def test_no_relation_forces_the_dropdown_with_zero(self):
        # dropdown_threshold: 0 renders the dropdown and then drops whatever is
        # picked in it; 1 renders the same dropdown and keeps the selection.
        bad = [l.strip() for l in lines()
               if re.match(r"^\s*dropdown_threshold:\s*0\s*$", l)]
        self.assertEqual(bad, [], "dropdown_threshold: 0 loses the selection")



class Structure(unittest.TestCase):
    """A config that does not parse is a CMS that does not open.

    Moving a field out of the form left its `hint:` line hanging under the
    field above it. Sveltia answered `YAMLParseError: Sequence item without -
    indicator`, /admin/ showed an error instead of the editor, and the whole
    suite stayed green — every other check in this file reads the config as
    lines and a dead config reads as fine.

    Not a YAML parser, which would cost the project a dependency it has done
    without. One rule instead, the one that broke: a field written on a single
    line owns nothing after it.
    """

    FLOW_ITEM = re.compile(r"^(\s*)-\s*\{.*\}\s*$")

    def test_nothing_hangs_under_a_one_line_field(self):
        bad = []
        owner = None
        for number, line in enumerate(lines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if owner is not None and len(line) - len(line.lstrip()) > owner:
                bad.append(f"config.yml:{number}: {stripped[:60]}")
            match = self.FLOW_ITEM.match(line)
            owner = len(match.group(1)) if match else None
        self.assertEqual(bad, [], f"lines hanging under a one-line field: {bad}")


class Reach(unittest.TestCase):
    """A file the collection cannot see is a file the editor cannot edit.

    Sveltia turns `path:` into a regex in which every `{{…}}` matches `[^/]+?`
    — no slashes. A template of three segments therefore lists only files
    exactly three levels under `folder:`, and everything shallower drops out of
    the CMS without a word. Merging the two event collections did that to
    thirty-six files, the regular classes among them.
    """

    def path_depth(self):
        for line in lines():
            match = re.match(r"^    path:\s*\"(.+)\"\s*$", line)
            if match:
                return match.group(1).count("/")
        return None

    def test_the_config_still_pins_a_path(self):
        self.assertIsNotNone(self.path_depth(), "no path template to check against")

    def test_every_event_sits_where_the_collection_looks(self):
        depth = self.path_depth()
        root = os.path.join(REPO_ROOT, "content", "events")
        bad = []
        for folder, _dirs, files in os.walk(root):
            for name in sorted(files):
                if not name.endswith(".md"):
                    continue
                relative = os.path.relpath(os.path.join(folder, name), root)
                if relative.count(os.sep) == depth:
                    continue
                # The marathon sub-site declares `translate: false` and the
                # collection filters it out anyway; it was never editable.
                if relative.split(os.sep)[0] == "2026-marathon":
                    continue
                bad.append(relative)
        self.assertEqual(bad, [], f"events the CMS cannot list: {bad[:6]}")


class People(unittest.TestCase):
    """A field with no reader is a trap for the next edit, not a feature.

    `people` / label „Skupina" on the people collection has no profile that
    sets it, no plugin that reads it, and no template that mentions it — the
    Marathon DJs page groups its cards with a hardcoded `slugs=` attribute
    instead (content/pages/marathon/djs-team.md). `people` is also the name
    of the collection itself and the relation target every `author` field
    points at, so a delete that matches on the bare name is a bug waiting to
    happen: every assertion below anchors on `label: Skupina` or on a
    field's position, never on the bare string `people`.
    """

    def collection_lines(self):
        """The `people` collection's own lines: header to the next top-level
        collection, or end of file. Scoping to this slice is what keeps
        `field_block` below from ever matching another collection's field of
        the same name."""
        all_lines = lines()
        start = None
        end = len(all_lines)
        for index, line in enumerate(all_lines):
            match = re.match(r"^  - name: (\S+)\s*$", line)
            if not match:
                continue
            if match.group(1) == "people":
                start = index
                continue
            if start is not None:
                end = index
                break
        self.assertIsNotNone(start, "no `people` collection in the CMS config at all")
        return all_lines[start:end]

    def field_names(self):
        """Ordered field names declared directly on the people collection,
        block-style or flow-style."""
        names = []
        for line in self.collection_lines():
            match = re.match(r"^      - \{?\s*name: ([\w-]+)", line)
            if match:
                names.append(match.group(1))
        return names

    def field_block(self, name):
        """Lines of the `- name: <name>` block among the people collection's
        OWN fields. Never call this with "people" — the collection's own
        header also reads `- name: people` and sits first in
        `collection_lines()`, so it would win the match instead of the field."""
        block_lines = self.collection_lines()
        start_re = re.compile(rf"^(\s*)-\s*\{{?\s*name:\s*{re.escape(name)}\b")
        for index, line in enumerate(block_lines):
            match = start_re.match(line)
            if not match:
                continue
            indent = len(match.group(1))
            block = [line]
            for following in block_lines[index + 1:]:
                if following.strip() and (len(following) - len(following.lstrip())) <= indent:
                    break
                block.append(following)
            return block
        return None

    def test_the_dead_skupina_field_is_removed(self):
        labels = [line for line in self.collection_lines()
                  if re.match(r"^\s*label:\s*Skupina\s*$", line)]
        self.assertEqual(labels, [], f"a people field still carries label: Skupina: {labels}")
        text = "\n".join(lines())
        self.assertNotIn("Skupina", text, "Skupina still appears in the raw config text")

    def test_only_that_field_went(self):
        fields = self.field_names()
        self.assertEqual(fields[:1], ["lang"], f"the shared lang field moved too: {fields}")
        self.assertEqual(
            fields[1:],
            ["title", "date", "author", "description", "preview_image", "llm_mirror", "body"],
            f"the people collection's fields no longer match, in order: {fields}",
        )

    def test_the_survivors_kept_their_shape(self):
        # The delete sits between these two — a slipped brace or a clipped
        # line here is exactly how a neighbour loses part of itself.
        preview = self.field_block("preview_image")
        mirror = self.field_block("llm_mirror")
        self.assertIsNotNone(preview, "preview_image missing from the people collection")
        self.assertIsNotNone(mirror, "llm_mirror missing from the people collection")
        preview_text = "\n".join(preview)
        mirror_text = "\n".join(mirror)
        for expected in ("widget: image", "required: false", "i18n: duplicate"):
            self.assertIn(expected, preview_text, f"preview_image lost: {expected}")
        for expected in ("widget: boolean", "required: false", "i18n: duplicate"):
            self.assertIn(expected, mirror_text, f"llm_mirror lost: {expected}")

    def test_the_people_collection_itself_survived(self):
        # The dead field and the collection share the literal name "people";
        # a delete broad enough to match both would still pass every other
        # test here, so the collection's own survival gets its own check.
        names = [re.match(r"^  - name: (\S+)", line).group(1) for line in lines()
                 if re.match(r"^  - name: \S+\s*$", line)]
        self.assertIn("people", names, "the people collection is gone, not just the field")
        self.assertIn("title", self.field_names(), "the people collection lost its title field")

    def test_the_relation_target_survived(self):
        # Every author field on every collection points `collection:` at
        # this same name — the second ambiguous reading of "people".
        block = self.field_block("author")
        self.assertIsNotNone(block, "the people collection lost its author field")
        self.assertIn("collection: people", "\n".join(block),
                      "the people collection's own author field lost its relation target")

    def test_the_marathon_djs_grouping_is_untouched(self):
        # The page that used to be this field's only imaginable consumer
        # groups its cards by a hardcoded slugs= attribute, not by this
        # field — deleting the field must leave this line alone.
        with open(DJS_TEAM, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn('slugs="balasz francesco veronika-kim vincent macka-siva"', text,
                      "the Marathon DJs page's hardcoded grouping moved")

    def test_the_config_around_the_deletion_still_parses(self):
        # A real YAML parser isn't a dependency this suite carries (see the
        # module docstring), so this reuses Structure's own rule — a field
        # written on one line owns nothing after it — scoped to the people
        # collection, which is the only place this edit can touch. A 6-line
        # delete that clips unevenly leaves a line hanging under
        # preview_image's one-liner; this catches it the same way Structure
        # would, without needing the whole file to already be broken.
        bad = []
        owner = None
        for line in self.collection_lines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if owner is not None and len(line) - len(line.lstrip()) > owner:
                bad.append(stripped[:60])
            match = re.match(r"^(\s*)-\s*\{.*\}\s*$", line)
            owner = len(match.group(1)) if match else None
        self.assertEqual(bad, [], f"lines hanging under a one-line field: {bad}")


class Pages(unittest.TestCase):
    """`content/pages/` joins the CMS after its round-trip test (#74).

    Sixty-seven files carry 232 widget tags, so the body stays raw and the
    form has to declare every key the files already use: Sveltia writes only
    declared fields, so a missing one (`month:`, `series:`, `save_as:`) is
    erased from a file the first time it is saved. Sveltia folder
    collections are not recursive by default, which once hid thirty-six
    events after a merge; the pages collection therefore nests one level
    deep, and the marathon sub-site opts out through `translate: false` in
    the front matter, the same flag the events collection relies on.
    """

    ROOT = os.path.join(REPO_ROOT, "content", "pages")

    def collection_lines(self):
        """The `pages` collection's own lines: header to the next top-level
        collection, or end of file."""
        all_lines = lines()
        start = None
        end = len(all_lines)
        for index, line in enumerate(all_lines):
            match = re.match(r"^  - name: (\S+)\s*$", line)
            if not match:
                continue
            if match.group(1) == "pages":
                start = index
                continue
            if start is not None:
                end = index
                break
        self.assertIsNotNone(start, "no `pages` collection in the CMS config")
        return all_lines[start:end]

    def field_names(self):
        """Field names declared on the pages collection, in order."""
        names = []
        for line in self.collection_lines():
            match = re.match(r"^      - \{?\s*name: ([\w-]+)", line)
            if match:
                names.append(match.group(1))
        return names

    def front_matter_keys(self):
        """Every front-matter key the pages files themselves use, marathon
        excepted (it is not part of the collection)."""
        keys = set()
        for folder, _dirs, files in os.walk(self.ROOT):
            for name in sorted(files):
                if not name.endswith(".md"):
                    continue
                path = os.path.join(folder, name)
                if f"{os.sep}marathon{os.sep}" in path:
                    continue
                with open(path, encoding="utf-8") as handle:
                    file_lines = handle.read().split("\n")
                if not file_lines or file_lines[0].strip() != "---":
                    continue
                for line in file_lines[1:]:
                    if line.strip() == "---":
                        break
                    match = re.match(r"^([A-Za-z_][\w-]*):", line)
                    if match:
                        keys.add(match.group(1))
        return keys

    def test_the_collection_exists_exactly_once(self):
        names = [match.group(1) for match in
                 (re.match(r"^  - name: (\S+)\s*$", line) for line in lines())
                 if match]
        self.assertEqual(names.count("pages"), 1,
                         f"the config declares `pages` {names.count('pages')} times: {names}")

    def test_it_points_at_content_pages(self):
        folders = [line.strip() for line in self.collection_lines()
                   if re.match(r"^    folder:\s*", line)]
        self.assertEqual(folders, ["folder: content/pages"],
                         f"the pages collection does not point at content/pages: {folders}")

    def field_block(self, name):
        """Lines of the `- name: <name>` block among the pages collection's
        own fields, or None."""
        block_lines = self.collection_lines()
        start_re = re.compile(rf"^(\s*)-\s*\{{?\s*name:\s*{re.escape(name)}\b")
        for index, line in enumerate(block_lines):
            match = start_re.match(line)
            if not match:
                continue
            indent = len(match.group(1))
            block = [line]
            for following in block_lines[index + 1:]:
                if following.strip() and (len(following) - len(following.lstrip())) <= indent:
                    break
                block.append(following)
            return block
        return None

    def test_the_body_is_raw(self):
        # 232 widget tags live in these bodies. Rich text is a Markdown
        # round-trip and rewrites them; raw mode does not touch the bytes.
        block = self.field_block("body")
        self.assertIsNotNone(block, "no body field on the pages collection")
        text = "\n".join(block)
        self.assertIn("widget: markdown", text, "the body is not a markdown field")
        self.assertIn("modes: [raw]", text, "the body is not raw; widget tags would be rewritten")

    def test_translations_pair_up(self):
        # Thirty-one `.en.md` twins sit next to the Czech files. Without
        # collection-level i18n they are separate entries, and saving one
        # would break the slug pairing Pelican links translations by.
        self.assertTrue(any(re.match(r"^    i18n: true\s*$", line)
                            for line in self.collection_lines()),
                        "the pages collection is not bilingual")

    def test_folders_stay_folders(self):
        # `subfolders: true` makes every subfolder an entry that needs an
        # index file. Our pages are regular files with their own names, at
        # one or two segments below content/pages.
        self.assertIn("subfolders: false", "\n".join(self.collection_lines()),
                      "the collection treats folders as entries")

    def test_every_page_sits_within_the_nested_depth(self):
        # A file deeper than `nested.depth` is silently invisible in the CMS:
        # no error, no listing. Everything under content/pages (marathon
        # excepted) must stay within reach.
        depth = None
        for line in self.collection_lines():
            match = re.match(r"^      depth: (\d+)\s*$", line)
            if match:
                depth = int(match.group(1))
        if depth is None:
            self.fail("the collection declares no nested depth")
        bad = []
        for folder, _dirs, files in os.walk(self.ROOT):
            for name in sorted(files):
                if not name.endswith(".md"):
                    continue
                path = os.path.join(folder, name)
                if f"{os.sep}marathon{os.sep}" in path:
                    continue
                relative = os.path.relpath(path, self.ROOT)
                if len(relative.split(os.sep)) > depth:
                    bad.append(relative)
        self.assertEqual(bad, [], f"pages the CMS cannot list: {bad[:6]}")

    def test_the_form_covers_every_key_the_files_use(self):
        declared = set(self.field_names()) | {"body"}
        missing = self.front_matter_keys() - declared
        self.assertEqual(missing, set(),
                         f"fields Sveltia would strip on first save: {sorted(missing)}")

    def test_marathon_is_not_editable(self):
        # The exclusion is carried by the files' own flag plus the filter,
        # not by the config comment alone. Sveltia sees only the front
        # matter, so every marathon file has to declare the flag itself.
        marathon = os.path.join(self.ROOT, "marathon")
        unflagged = []
        for folder, _dirs, files in os.walk(marathon):
            for name in sorted(files):
                if not name.endswith(".md"):
                    continue
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    if "translate: false" not in handle.read():
                        unflagged.append(name)
        self.assertEqual(unflagged, [],
                         f"marathon files without `translate: false`: {unflagged}")
        filters = [line.strip() for line in self.collection_lines()
                   if re.match(r"^    filter:\s*", line)]
        self.assertEqual(filters, ["filter: { field: translate, value: null }"],
                         f"the pages collection does not filter on translate: {filters}")
        offered = [line.strip() for line in lines()
                   if re.match(r"^    (folder|path):\s*", line) and "marathon" in line]
        self.assertEqual(offered, [],
                         f"a collection offers marathon files directly: {offered}")


class SveltiaPin(unittest.TestCase):
    """The pages collection needs `nested.subfolders` (#74).

    Sveltia 0.208.x and older answer "Nested collections are not yet
    supported" and list only the files in the root folder. 0.209.0 is the
    first build whose dist code reads `nested.subfolders`.
    """

    MINIMUM = (0, 209, 0)
    ADMIN_PAGE = os.path.join(REPO_ROOT, "content", "extra", "admin", "index.html")

    def pinned_version(self):
        with open(self.ADMIN_PAGE, encoding="utf-8") as handle:
            match = re.search(r"@sveltia/cms@(\d+)\.(\d+)\.(\d+)/dist/", handle.read())
        self.assertIsNotNone(match, "the admin page pins no Sveltia version")
        return tuple(int(part) for part in match.groups())

    def test_the_pin_supports_nested_collections(self):
        self.assertGreaterEqual(
            self.pinned_version(), self.MINIMUM,
            "the pinned Sveltia ignores `nested`; the pages collection would list root files only")


class PagesFrontMatterOrder(unittest.TestCase):
    """Sveltia writes keys in the declared field order. A page whose keys
    are in another order shows a diff on the first save with no edit, and
    a save of a Czech page rewrites its English twin the same way."""

    def test_the_index_twin_keys_follow_the_field_order(self):
        declared = Pages().field_names()
        path = os.path.join(REPO_ROOT, "content", "pages", "index.en.md")
        with open(path, encoding="utf-8") as handle:
            file_lines = handle.read().split("\n")
        keys = []
        for line in file_lines[1:]:
            if line.strip() == "---":
                break
            match = re.match(r"^([A-Za-z_][\w-]*):", line)
            if match:
                keys.append(match.group(1))
        expected = sorted(keys, key=declared.index)
        self.assertEqual(keys, expected, "index.en.md keys are not in the declared field order")
