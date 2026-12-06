"""Holds that the home page and every tab that can show several repositories have their text in doc/."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "build"))
import pages  # noqa: E402

GROUPS = os.path.join(os.path.dirname(__file__), "..", "doc", "groups")

HOME = os.path.join(os.path.dirname(__file__), "..", "doc", "home.md")


class OverviewTextsTest(unittest.TestCase):

    def test_every_tab_that_can_hold_several_repositories_has_a_text_with_the_place_for_them(self):
        # A missing text fails the build only on the day the tab's second repository gets pages.
        several = [pages.slug(tab) for tab, members in pages.GROUPS if len(members) > 1]
        self.assertIn("agents", several)
        for tab in several:
            with open(os.path.join(GROUPS, f"{tab}.md"), encoding="utf-8") as file:
                self.assertEqual(file.read().count(pages.MARKER), 1, tab)

    def test_no_text_lies_there_for_a_tab_the_menu_does_not_have(self):
        # A text for a renamed tab would be changed by hand and never shown.
        tabs = {f"{pages.slug(tab)}.md" for tab, _ in pages.GROUPS}
        self.assertEqual(sorted(set(os.listdir(GROUPS)) - tabs), [])

    def test_the_home_page_holds_the_places_for_the_ways_in_and_the_parts(self):
        # Without them the home page would be built with no way in and no table of the parts.
        with open(HOME, encoding="utf-8") as file:
            text = file.read()
        self.assertEqual((text.count(pages.WAYS_MARKER), text.count(pages.PARTS_MARKER)), (1, 1))
        # The ways in come before the table of the parts.
        self.assertLess(text.index(pages.WAYS_MARKER), text.index(pages.PARTS_MARKER))


if __name__ == "__main__":
    unittest.main()
