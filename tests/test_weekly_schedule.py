"""The weekly schedule: every regular class once, under the day it runs on."""
import os
import re
import unittest
from datetime import datetime, timedelta
from html import unescape

from tests import BUILD_CLOCK, build_site, content_events, plugin_path  # noqa: F401

from calendarium.grouping import group_events

LESSONS_PAGE = "tango-lekce-brno"

# What belongs in the schedule is read from the events themselves, never typed
# out here. A copied list of real slugs went stale the moment an organiser
# edited a class in the CMS (a deleted course turned the suite red although the
# site was right) and was blind the other way: a new class missing from the
# schedule passed, because nobody had added it to the list.
#
# The rule mirrors the widget on the lessons page (filter_by_type="class",
# days="365", group_by="weekday"), on the pinned BUILD_CLOCK: a Czech class
# with a recurrence rule that is still running on that day and starts within
# the next 365 days. One-off classes are the ones with no rule at all.
SCHEDULE_DAYS = 365
DAY_NAMES = ("Pondělí", "Úterý", "Středa", "Čtvrtek", "Pátek", "Sobota", "Neděle")


def classes_in_content():
    """(recurring {slug: Czech day name}, one-off slugs) read from content/events."""
    from recurring_events import recurrence_parts
    now = datetime.strptime(BUILD_CLOCK, "%Y-%m-%d %H:%M:%S")
    horizon = now + timedelta(days=SCHEDULE_DAYS)
    recurring, one_off = {}, []
    for event in content_events():
        meta = event["meta"]
        if meta.get("event-type") != "class":
            continue
        rule = recurrence_parts(meta)
        if rule is None:
            one_off.append(event["slug"])
            continue
        until = meta.get("recurrence-until")
        if until and datetime.strptime(until, "%Y-%m-%d") < now:
            continue
        if datetime.strptime(meta["event-start"], "%Y-%m-%d %H:%M:%S") > horizon:
            continue
        recurring[event["slug"]] = DAY_NAMES[rule["weekday"]]
    return recurring, one_off


class _Event:
    def __init__(self, slug, start, recurrence=None):
        self.slug = slug
        self.metadata = {"event-start": start}
        if recurrence:
            self.metadata["recurrence"] = recurrence

class Grouping(unittest.TestCase):
    def group(self, events, lang="cs"):
        return group_events(events, "weekday", lang)

    def test_events_land_under_the_day_they_repeat_on(self):
        grouped = self.group([
            _Event("a", "2026-09-15 19:15:00", "weekly tuesday"),
            _Event("b", "2026-09-14 17:45:00", "weekly monday"),
        ])
        self.assertEqual([headline for headline, _events, _meta in grouped],
                         ["Pondělí", "Úterý"])

    def test_the_days_run_monday_to_sunday(self):
        grouped = self.group([
            _Event("sun", "2026-09-20 18:45:00", "weekly sunday"),
            _Event("wed", "2026-09-16 18:00:00", "weekly wednesday"),
            _Event("mon", "2026-09-14 17:45:00", "weekly monday"),
        ])
        self.assertEqual([headline for headline, _e, _m in grouped],
                         ["Pondělí", "Středa", "Neděle"])

    def test_a_day_nobody_teaches_on_is_not_printed(self):
        grouped = self.group([_Event("a", "2026-09-15 19:15:00", "weekly tuesday")])
        self.assertEqual(len(grouped), 1)

    def test_one_card_per_class_however_many_occurrences_arrive(self):
        grouped = self.group([
            _Event("kurz", "2026-09-15 19:15:00", "weekly tuesday"),
            _Event("kurz", "2026-09-22 19:15:00", "weekly tuesday"),
            _Event("kurz", "2026-09-29 19:15:00", "weekly tuesday"),
        ])
        self.assertEqual(len(grouped[0][1]), 1)

    def test_the_earliest_occurrence_is_the_one_kept(self):
        grouped = self.group([
            _Event("kurz", "2026-09-22 19:15:00", "weekly tuesday"),
            _Event("kurz", "2026-09-15 19:15:00", "weekly tuesday"),
        ])
        self.assertEqual(grouped[0][1][0].metadata["event-start"], "2026-09-15 19:15:00")

    def test_a_one_off_is_not_a_schedule_row(self):
        grouped = self.group([
            _Event("jednorazova", "2026-09-15 19:15:00"),
            _Event("kurz", "2026-09-15 19:15:00", "weekly tuesday"),
        ])
        self.assertEqual([event.slug for event in grouped[0][1]], ["kurz"])

    def test_within_a_day_the_earlier_class_comes_first(self):
        grouped = self.group([
            _Event("late", "2026-09-16 19:15:00", "weekly wednesday"),
            _Event("early", "2026-09-16 18:00:00", "weekly wednesday"),
        ])
        self.assertEqual([event.slug for event in grouped[0][1]], ["early", "late"])

    def test_the_hour_orders_the_day_even_when_the_courses_started_months_apart(self):
        grouped = self.group([
            _Event("since-march", "2026-03-04 19:00:00", "weekly wednesday"),
            _Event("from-september", "2026-09-16 18:00:00", "weekly wednesday"),
        ])
        self.assertEqual([event.slug for event in grouped[0][1]],
                         ["from-september", "since-march"])

    def test_english_names_the_days_in_english(self):
        grouped = self.group([_Event("a", "2026-09-15 19:15:00", "weekly tuesday")], "en")
        self.assertEqual(grouped[0][0], "Tuesday")

    def test_nothing_to_schedule_is_no_schedule(self):
        self.assertEqual(self.group([]), [])
        self.assertEqual(self.group([_Event("a", "2026-09-15 19:15:00")]), [])

class BuiltPage(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.output = build_site()
        with open(os.path.join(cls.output, LESSONS_PAGE, "index.html"),
                  encoding="utf-8") as handle:
            cls.html = handle.read()
        cls.recurring, cls.one_off = classes_in_content()

    def test_the_content_has_regular_classes_to_check(self):
        # Guards the reader above: if it ever finds nothing, every test below
        # would pass on an empty list.
        self.assertTrue(self.recurring, "no recurring class found in content/events")

    def links(self, slug):
        return len(re.findall(rf'href="[^"]*/{re.escape(slug)}/"', self.html))

    def test_every_regular_class_is_on_the_page(self):
        missing = [slug for slug in self.recurring if not self.links(slug)]
        self.assertEqual(missing, [],
                         f"regular classes missing from the schedule; clock {BUILD_CLOCK}")

    def test_no_class_is_listed_twice(self):
        twice = {slug: self.links(slug) for slug in self.recurring
                 if self.links(slug) > 1}
        self.assertEqual(twice, {}, f"a class repeats in the schedule: {twice}")

    def test_the_day_headings_are_there(self):
        text = " ".join(unescape(re.sub(r"<[^>]+>", " ", self.html)).split())
        for day in sorted(set(self.recurring.values())):
            with self.subTest(day):
                self.assertIn(day, text)

    def test_a_one_off_lesson_is_not_in_the_schedule(self):
        for slug in self.one_off:
            with self.subTest(slug):
                self.assertEqual(self.links(slug), 0,
                                 "a one-off reads as a weekly commitment")

if __name__ == "__main__":
    unittest.main()
