"""What a repeating event says on its own page and in its structured data."""
import json
import os
import re
import unittest
from html import unescape

from tests import build_site, content_events, plugin_path  # noqa: F401

import pelicanconf
import recurring_events

DAYS_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def pick_events():
    """A weekly event with an English twin, and an event that does not repeat.

    Chosen by what they are, not by name: the CMS deletes and renames events,
    and a typed-out slug turned the suite red over a course that was simply
    over. Sorted by path, so the same repo always tests the same two pages.
    """
    weekly = one_off = None
    for event in content_events():
        parts = recurring_events.recurrence_parts(event["meta"])
        if weekly is None and event["en"] and parts and parts["freq"] == "weekly":
            weekly = (event, parts["weekday"])
        if one_off is None and not event["meta"].get("recurrence"):
            one_off = event
    return weekly, one_off

def read(output, *parts):
    with open(os.path.join(output, *parts, "index.html"), encoding="utf-8") as handle:
        return handle.read()

def when_row(html, label):
    match = re.search(r"<dt>\s*" + re.escape(label) + r"\s*</dt>\s*<dd>(.*?)</dd>",
                      html, re.DOTALL)
    if match is None:
        return None
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", match.group(1))).split())

def event_ld(html):
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                            html, re.DOTALL):
        data = json.loads(block)
        if data.get("@type") == "Event":
            return data
    return None

class Parts(unittest.TestCase):

    def parts(self, value):
        return recurring_events.recurrence_parts({"recurrence": value})

    def test_a_weekly_rule_names_its_weekday(self):
        parts = self.parts("weekly tuesday")
        self.assertIsNotNone(parts)
        self.assertEqual(parts["freq"], "weekly")
        self.assertEqual(parts["weekday"], 1)  # Monday is 0, like datetime

    def test_an_until_date_comes_back_as_a_date(self):
        parts = self.parts("weekly monday until 2026-12-16")
        self.assertEqual(parts["until"].strftime("%Y-%m-%d"), "2026-12-16")

    def test_no_recurrence_is_nothing(self):
        for value in (None, "", "   "):
            self.assertIsNone(self.parts(value))

    def test_a_rule_nobody_recognises_is_nothing(self):
        self.assertIsNone(self.parts("kazdy tyden v utery"))

    def test_a_monthly_rule_is_read_but_not_weekly(self):
        parts = self.parts("monthly 1 sunday")
        self.assertIsNotNone(parts)
        self.assertEqual(parts["freq"], "monthly")

class Sentence(unittest.TestCase):

    def line(self, value, lang="cs", start="2026-09-15 19:15:00", end="2026-09-15 20:30:00"):
        return pelicanconf.recurrence_line(
            {"recurrence": value, "event-start": start, "event-end": end}, lang)

    def test_czech_names_the_weekday_in_the_right_case(self):
        self.assertEqual(self.line("weekly tuesday"),
                         "každé úterý 19:15 – 20:30, od 15. 09. 2026")
        self.assertTrue(self.line("weekly wednesday").startswith("každou středu"))

    def test_english_says_every_weekday(self):
        self.assertEqual(self.line("weekly tuesday", "en"),
                         "every Tuesday 19:15 – 20:30, from 15 September 2026")

    def test_an_end_of_series_is_said_too(self):
        self.assertEqual(self.line("weekly tuesday until 2026-12-16"),
                         "každé úterý 19:15 – 20:30, od 15. 09. 2026 do 16. 12. 2026")

    def test_an_event_that_does_not_repeat_gets_no_line(self):
        self.assertEqual(self.line(None), "")

    def test_a_rule_the_build_ignores_gets_no_line(self):
        self.assertEqual(self.line("monthly 1 sunday"), "")

class Schedule(unittest.TestCase):

    def schedule(self, value):
        return pelicanconf.event_schedule({
            "recurrence": value,
            "event-start": "2026-09-15 19:15:00",
            "event-end": "2026-09-15 20:30:00"})

    def test_a_weekly_event_gets_a_weekly_schedule(self):
        schedule = self.schedule("weekly tuesday")
        self.assertEqual(schedule["@type"], "Schedule")
        self.assertEqual(schedule["repeatFrequency"], "P1W")
        self.assertEqual(schedule["byDay"], "https://schema.org/Tuesday")
        self.assertEqual(schedule["startDate"], "2026-09-15")
        self.assertEqual(schedule["startTime"], "19:15")
        self.assertEqual(schedule["endTime"], "20:30")
        self.assertEqual(schedule["scheduleTimezone"], "Europe/Prague")

    def test_the_end_of_the_series_is_the_schedule_end(self):
        self.assertEqual(self.schedule("weekly tuesday until 2026-12-16")["endDate"],
                         "2026-12-16")

    def test_an_event_that_does_not_repeat_gets_none(self):
        self.assertIsNone(self.schedule(None))

class SameThingTwoWays(unittest.TestCase):

    OLD = {"recurrence": "weekly tuesday until 2026-12-16",
           "event-start": "2026-09-15 19:15:00",
           "event-end": "2026-09-15 20:30:00"}
    NEW = {"recurrence": "weekly", "recurrence-until": "2026-12-16",
           "event-start": "2026-09-15 19:15:00",
           "event-end": "2026-09-15 20:30:00"}

    def test_both_shapes_give_the_reader_the_same_line(self):
        for lang in ("cs", "en"):
            with self.subTest(lang):
                self.assertEqual(pelicanconf.recurrence_line(self.NEW, lang),
                                 pelicanconf.recurrence_line(self.OLD, lang))

    def test_both_shapes_give_a_search_engine_the_same_schedule(self):
        self.assertEqual(pelicanconf.event_schedule(self.NEW),
                         pelicanconf.event_schedule(self.OLD))


class BuiltSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = build_site()
        (weekly, cls.weekday), one_off = pick_events()
        cls.weekly, cls.weekly_meta = weekly["slug"], weekly["meta"]
        cls.one_off = one_off["slug"]

    def test_the_czech_page_says_what_the_file_says(self):
        expected = pelicanconf.recurrence_line(self.weekly_meta, "cs")
        self.assertTrue(expected.startswith("každ"), expected)
        self.assertEqual(when_row(read(self.output, self.weekly), "Kdy"), expected)

    def test_the_english_page_says_what_the_file_says(self):
        expected = pelicanconf.recurrence_line(self.weekly_meta, "en")
        self.assertTrue(expected.startswith("every " + DAYS_EN[self.weekday]), expected)
        self.assertEqual(when_row(read(self.output, "en", self.weekly), "When"), expected)

    def test_the_structured_data_carries_the_schedule(self):
        schedule = event_ld(read(self.output, self.weekly)).get("eventSchedule")
        self.assertIsNotNone(schedule, "Google is still told this is one evening")
        self.assertEqual(schedule["repeatFrequency"], "P1W")
        self.assertEqual(schedule["byDay"], "https://schema.org/" + DAYS_EN[self.weekday])

    def test_a_one_off_event_is_untouched(self):
        html = read(self.output, self.one_off)
        self.assertNotIn("eventSchedule", html)
        row = when_row(html, "Kdy")
        self.assertIsNotNone(row, f"{self.one_off} lost its date row")
        self.assertRegex(row, r"^\d{1,2}\. \d{2}\. \d{4}")

if __name__ == "__main__":
    unittest.main()
