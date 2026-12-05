"""The Nostr echo. It posts publicly and cannot un-post.

So the tests that matter are the ones about not posting: the first-run guard,
the flood guard, and never announcing the same article twice.
"""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests import script_path  # noqa: F401

import publish_social


FEED = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
{entries}
</feed>"""

ENTRY = """<entry>
  <title>{title}</title>
  <link href="https://brnosaires.com/{slug}/" rel="alternate"/>
  <id>tag:brnosaires.com,2026-01-0{n}:/{slug}/</id>
  <published>2026-01-0{n}T19:00:00+01:00</published>
</entry>"""


def feed(count):
    """Newest first, as Pelican writes it."""
    return FEED.format(entries="\n".join(
        ENTRY.format(title=f"Akce {n}", slug=f"akce-{n}", n=n)
        for n in range(count, 0, -1)))


class Parsing(unittest.TestCase):
    def test_entries_come_out_newest_first(self):
        entries = publish_social.parse_feed(feed(3))
        self.assertEqual([e["title"] for e in entries], ["Akce 3", "Akce 2", "Akce 1"])
        self.assertEqual(entries[0]["url"], "https://brnosaires.com/akce-3/")


class Compose(unittest.TestCase):
    def test_title_blank_line_url(self):
        text = publish_social.compose(
            {"title": "Milonga u Draka", "url": "https://brnosaires.com/x/"})
        self.assertEqual(text, "Milonga u Draka\n\nhttps://brnosaires.com/x/")

    def test_no_truncation(self):
        # The 500-char cap was Mastodon's; Nostr has none. The announcement
        # is the title and the canonical URL, whole.
        title = "á" * 900
        self.assertEqual(
            publish_social.compose({"title": title, "url": "https://brnosaires.com/x/"}),
            f"{title}\n\nhttps://brnosaires.com/x/")

    def test_the_picture_goes_on_its_own_line_after_the_link(self):
        # Nostr clients render an image URL in a note as the picture; there
        # is no attachment field. Without it most readers saw a bare link.
        text = publish_social.compose(
            {"title": "Milonga", "url": "https://brnosaires.com/x/"},
            "https://brnosaires.com/images/x.jpg")
        self.assertEqual(text, "Milonga\n\nhttps://brnosaires.com/x/"
                               "\n\nhttps://brnosaires.com/images/x.jpg")


class ComposeWithDescription(unittest.TestCase):
    def test_title_description_link_picture(self):
        # Without the description the note was a title and a bare link.
        text = publish_social.compose(
            {"title": "Brunch milonga", "url": "https://brnosaires.com/x/"},
            "https://brnosaires.com/images/x.jpg", "Tango a brunch v Sesamu.")
        self.assertEqual(text.split("\n\n"), [
            "Brunch milonga", "Tango a brunch v Sesamu.",
            "https://brnosaires.com/x/", "https://brnosaires.com/images/x.jpg"])


class Hashtags(unittest.TestCase):
    def test_an_event_gets_its_event_type(self):
        self.assertEqual(publish_social.hashtags("workshop"),
                         ["tango", "argentinetango", "brno", "tangoworkshop"])

    def test_a_workshop_is_not_tagged_milonga(self):
        # People follow #milonga to find milongas.
        self.assertNotIn("milonga", publish_social.hashtags("workshop"))
        self.assertIn("milonga", publish_social.hashtags("milonga"))

    def test_curiosities_and_announcements_get_their_own(self):
        self.assertIn("tangoculture", publish_social.hashtags("curiosity"))
        self.assertIn("tangonews", publish_social.hashtags("announcement"))

    def test_unknown_or_missing_type_gets_the_base_only(self):
        for kind in (None, "", "something-new"):
            self.assertEqual(publish_social.hashtags(kind),
                             list(publish_social.NOSTR_HASHTAGS))

    def test_hashtags_are_in_the_text_before_the_picture(self):
        text = publish_social.compose(
            {"title": "Milonga", "url": "https://brnosaires.com/x/"},
            "https://brnosaires.com/x.jpg", "Popis.", ["tango", "milonga"])
        self.assertEqual(text.split("\n\n"), [
            "Milonga", "Popis.", "https://brnosaires.com/x/",
            "#tango #milonga", "https://brnosaires.com/x.jpg"])


class PageMeta(unittest.TestCase):
    def fetch(self, page):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = page.encode()
        with mock.patch("urllib.request.urlopen", return_value=response), \
             mock.patch.object(publish_social, "log", lambda message: None):
            return publish_social.page_meta("https://brnosaires.com/x/")

    def test_reads_og_image(self):
        self.assertEqual(self.fetch(
            '<meta property="og:image" content="https://brnosaires.com/a%20b.jpg?x=1&amp;y=2">'
        )["image"], "https://brnosaires.com/a%20b.jpg?x=1&y=2")

    def test_reads_the_seo_description(self):
        self.assertEqual(self.fetch(
            '<meta name="description" content="Tango &amp; brunch. DJ Peter.">'
        )["description"], "Tango & brunch. DJ Peter.")

    def test_the_event_type_wins_over_the_post_type(self):
        self.assertEqual(self.fetch(
            '<meta property="article:section" content="event">'
            '<meta property="article:tag" content="praktika">')["kind"], "praktika")

    def test_the_post_type_when_there_is_no_event_type(self):
        self.assertEqual(self.fetch(
            '<meta property="article:section" content="curiosity">')["kind"], "curiosity")

    def test_falls_back_to_og_description(self):
        self.assertEqual(self.fetch(
            '<meta property="og:description" content="Jen og.">')["description"], "Jen og.")

    def test_a_page_without_them_gives_none(self):
        self.assertEqual(self.fetch("<html></html>"), {"image": None, "description": None, "kind": None})

    def test_a_failed_fetch_gives_none_not_a_crash(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("down")), \
             mock.patch.object(publish_social, "log", lambda message: None):
            self.assertEqual(publish_social.page_meta("https://brnosaires.com/x/"),
                             {"image": None, "description": None, "kind": None})


class _Harness(unittest.TestCase):
    """Runs main() against a local feed file with the senders stubbed out."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.state = os.path.join(self.dir, "state.json")
        self.feed_path = os.path.join(self.dir, "feed.xml")
        self.sent = []
        self.stamps = []

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def write_feed(self, count):
        with open(self.feed_path, "w", encoding="utf-8") as handle:
            handle.write(feed(count))

    def write_state(self, ids):
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump({"published": list(ids)}, handle)

    def read_state(self):
        """{entry id -> set of networks it went to}, or None if never written."""
        if not os.path.exists(self.state):
            return None
        with open(self.state, encoding="utf-8") as handle:
            published = json.load(handle)["published"]
        return {key: set(value) for key, value in published.items()}

    def run_main(self, nostr=True, argv=None):
        def fake_nostr(text, dry_run, created_at=None, image=None, tags=None):
            if not nostr:
                return None
            self.sent.append(text)
            self.stamps.append(created_at)
            return True

        with mock.patch.object(publish_social, "post_nostr", fake_nostr), \
             mock.patch.object(publish_social, "page_meta",
                               lambda url: {"image": None, "description": None, "kind": None}), \
             mock.patch.object(publish_social, "log", lambda message: None), \
             mock.patch("sys.argv", ["publish_social.py",
                                     "--feed-url", self.feed_path,
                                     "--state", self.state] + (argv or [])):
            return publish_social.main()


class FirstRun(_Harness):
    def test_records_everything_without_posting(self):
        # Switching this on must not dump the whole back catalogue into a
        # timeline.
        self.write_feed(5)
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.sent, [])
        self.assertEqual(len(self.read_state()), 5)

    def test_the_next_new_article_is_then_announced(self):
        self.write_feed(5)
        self.run_main()
        self.write_feed(6)
        self.run_main()
        self.assertEqual(len(self.sent), 1)
        self.assertIn("Akce 6", self.sent[0])


class Idempotence(_Harness):
    def test_nothing_new_posts_nothing(self):
        self.write_feed(3)
        self.run_main()
        self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.sent, [])

    def test_an_article_is_never_posted_twice(self):
        self.write_feed(3)
        self.run_main()
        self.write_feed(4)
        self.run_main()
        self.run_main()
        self.run_main()
        self.assertEqual(len(self.sent), 1)

    def test_new_entries_go_out_oldest_first(self):
        self.write_feed(2)
        self.run_main()
        self.write_feed(4)
        self.run_main()
        self.assertEqual([t.split("\n")[0] for t in self.sent], ["Akce 3", "Akce 4"])


class Guards(_Harness):
    def test_never_more_than_max_per_run(self):
        self.write_feed(1)
        self.run_main()
        self.write_feed(20)
        self.run_main()
        self.assertEqual(len(self.sent), publish_social.MAX_PER_RUN)

    def test_the_overflow_waits_rather_than_being_dropped(self):
        # An editor adding a month of milongas in one push is normal here. The
        # overflow used to be recorded as sent and then never announced.
        self.write_feed(1)
        self.run_main()
        self.write_feed(9)
        self.run_main()
        self.run_main()
        titles = sorted(t.split("\n")[0] for t in self.sent)
        self.assertEqual(titles, sorted(f"Akce {n}" for n in range(2, 10)))

    def test_the_soonest_events_go_first(self):
        # The feed is newest-first and "newest" here is the furthest-future
        # event, so slicing it as-is announced the far ones and dropped the
        # imminent ones.
        self.write_feed(1)
        self.run_main()
        self.write_feed(9)
        self.run_main()
        self.assertEqual([t.split("\n")[0] for t in self.sent],
                         [f"Akce {n}" for n in range(2, 7)])

    def test_no_network_configured_sends_nothing(self):
        self.write_feed(3)
        self.run_main()
        self.write_feed(4)
        self.assertEqual(self.run_main(nostr=False), 0)
        self.assertEqual(self.sent, [])


class Failure(_Harness):
    ENTRY_2 = "tag:brnosaires.com,2026-01-02:/akce-2/"

    def test_a_failed_send_is_retried_next_run(self):
        self.write_feed(1)
        self.run_main()
        self.write_feed(2)

        calls = []

        def flaky(text, dry_run, created_at=None, image=None, tags=None):
            calls.append(text)
            return len(calls) > 1  # fails the first time, succeeds after

        with mock.patch.object(publish_social, "post_nostr", flaky), \
             mock.patch.object(publish_social, "page_meta",
                               lambda url: {"image": None, "description": None, "kind": None}), \
             mock.patch.object(publish_social, "log", lambda message: None), \
             mock.patch("sys.argv", ["publish_social.py", "--feed-url",
                                     self.feed_path, "--state", self.state]):
            publish_social.main()
            self.assertNotIn("Nostr", self.read_state()[self.ENTRY_2],
                             "a failed send was recorded as delivered")
            publish_social.main()
        self.assertEqual(len(calls), 2, "the failed entry was not retried")
        self.assertIn("Nostr", self.read_state()[self.ENTRY_2])

    def test_dry_run_never_writes_state(self):
        self.write_feed(2)
        self.run_main(argv=["--dry-run"])
        self.assertIsNone(self.read_state())


class Resend(_Harness):
    """An editor writes ["resend"] into the state file to announce an
    article recorded at bootstrap, or one worth repeating."""

    ENTRY_2 = "tag:brnosaires.com,2026-01-02:/akce-2/"

    def mark_for_resend(self):
        with open(self.state, encoding="utf-8") as handle:
            state = json.load(handle)
        state["published"][self.ENTRY_2] = [publish_social.RESEND]
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump(state, handle)

    def test_a_bootstrapped_article_marked_resend_goes_out_once(self):
        self.write_feed(3)
        self.run_main()
        self.mark_for_resend()
        self.run_main()
        self.run_main()
        self.assertEqual([t.split("\n")[0] for t in self.sent], ["Akce 2"])
        self.assertEqual(self.read_state()[self.ENTRY_2], {"Nostr"})

    def test_a_resend_is_dated_today_not_by_the_article(self):
        # Dated by `published`, it would land weeks down every timeline.
        self.write_feed(3)
        self.run_main()
        self.mark_for_resend()
        self.run_main()
        self.assertEqual(self.stamps, [publish_social.stable_created_at(None)])
        self.assertNotEqual(self.stamps[0], publish_social.stable_created_at(
            "2026-01-02T19:00:00+01:00"))


class StableTimestamp(unittest.TestCase):
    """Nostr has no idempotency key; the event id hashes created_at, so a
    wall-clock timestamp turns every retry into a second public note."""

    def test_derived_from_the_articles_published_date(self):
        stamp = publish_social.stable_created_at("2026-01-02T19:00:00+01:00",
                                                 now=2_000_000_000)
        self.assertEqual(stamp, publish_social.stable_created_at(
            "2026-01-02T19:00:00+01:00", now=2_000_000_001))

    def test_never_in_the_future(self):
        # Relays reject far-future events; the marathon pages are dated ahead
        # of today, and their feed entries carry those dates.
        now = 1_000_000_000
        self.assertLessEqual(
            publish_social.stable_created_at("2099-01-01T00:00:00+00:00", now=now), now)

    def test_a_future_date_falls_back_to_the_start_of_the_day(self):
        # This site announces events before they happen, so `published` is
        # usually in the future and relays reject a future timestamp. Clamping
        # to `now` would move every second and defeat the point.
        now = 1_000_000_000
        first = publish_social.stable_created_at("2099-01-01T00:00:00+00:00", now=now)
        second = publish_social.stable_created_at("2099-01-01T00:00:00+00:00",
                                                  now=now + 3600)
        self.assertEqual(first, second)
        self.assertLessEqual(first, now)

    def test_a_missing_or_unparseable_date_also_gets_a_stable_value(self):
        now = 1_000_000_000
        for value in ("", None, "not a date"):
            self.assertEqual(publish_social.stable_created_at(value, now=now),
                             publish_social.stable_created_at(value, now=now + 60))


class Bech32(unittest.TestCase):
    def test_decodes_a_known_nsec(self):
        # nsec for the all-0x11 key, produced by a reference bech32 encoder.
        nsec = ("nsec1zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zygs4rm7hz")
        self.assertEqual(publish_social._bech32_decode_to_bytes(nsec).hex(),
                         "11" * 32)

    def test_a_non_bech32_string_raises(self):
        with self.assertRaises(ValueError):
            publish_social._bech32_decode_to_bytes("not-a-key")


class NostrEvent(unittest.TestCase):
    """NIP-01: the id is sha256 over a compact JSON array, signed Schnorr."""

    def test_id_and_signature_are_valid(self):
        try:
            from coincurve import PrivateKey, PublicKeyXOnly
        except ImportError:
            self.skipTest("coincurve not installed (requirements-social.txt)")
        import hashlib

        key = PrivateKey(bytes.fromhex("11" * 32))
        pubkey = key.public_key_xonly.format().hex()
        text = "Milonga u Draka\n\nhttps://brnosaires.com/x/ — ěščř"
        serialised = json.dumps([0, pubkey, 1760000000, 1, [], text],
                                separators=(",", ":"), ensure_ascii=False)
        event_id = hashlib.sha256(serialised.encode()).hexdigest()
        signature = key.sign_schnorr(bytes.fromhex(event_id))
        self.assertTrue(PublicKeyXOnly(bytes.fromhex(pubkey)).verify(
            signature, bytes.fromhex(event_id)))

    def test_the_event_the_script_builds_hashes_its_own_tags(self):
        """The id must cover the tags the event actually carries.

        Built through publish_social.build_nostr_event rather than rebuilt
        here: the other tests in this class hand-roll the serialisation, so
        they would pass unchanged while the script hashed `[]` and shipped
        tags — an id that does not match its own event, which every relay
        rejects and no amount of local testing would show.
        """
        try:
            from coincurve import PublicKeyXOnly
        except ImportError:
            self.skipTest("coincurve not installed (requirements-social.txt)")
        import hashlib

        import publish_social

        event = publish_social.build_nostr_event(
            "Milonga u Draka\n\nhttps://brnosaires.com/x/ — ěščř",
            bytes.fromhex("11" * 32), created_at=1760000000)

        self.assertEqual(event["tags"],
                         [["t", t] for t in publish_social.NOSTR_HASHTAGS])
        self.assertTrue(event["tags"], "an untagged note is invisible on Nostr")
        self._verify(event)

    def test_a_picture_adds_an_imeta_tag_the_id_covers(self):
        # NIP-92: clients use it to know the URL in the text is an image.
        try:
            import coincurve  # noqa: F401
        except ImportError:
            self.skipTest("coincurve not installed (requirements-social.txt)")
        image = "https://brnosaires.com/images/events/brunch%20milonga5.jpg"
        event = publish_social.build_nostr_event(
            f"Brunch\n\nhttps://brnosaires.com/x/\n\n{image}",
            bytes.fromhex("11" * 32), created_at=1760000000, image=image,
            tags=publish_social.hashtags("milonga"))
        self.assertIn(["t", "milonga"], event["tags"])
        self.assertIn(["imeta", f"url {image}", "m image/jpeg"], event["tags"])
        self._verify(event)

    def _verify(self, event):
        from coincurve import PublicKeyXOnly
        import hashlib

        recomputed = hashlib.sha256(json.dumps(
            [0, event["pubkey"], event["created_at"], event["kind"],
             event["tags"], event["content"]],
            separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(event["id"], recomputed, "id does not cover the tags")
        self.assertTrue(PublicKeyXOnly(bytes.fromhex(event["pubkey"])).verify(
            bytes.fromhex(event["sig"]), bytes.fromhex(event["id"])))

    def test_serialisation_keeps_non_ascii_unescaped(self):
        # ensure_ascii=True would change the bytes hashed and every relay would
        # reject the event id.
        serialised = json.dumps([0, "pub", 1, 1, [], "ěščř"],
                                separators=(",", ":"), ensure_ascii=False)
        self.assertIn("ěščř", serialised)
        self.assertNotIn(" ", serialised)


if __name__ == "__main__":
    unittest.main()
