import wikipediaapi
from tests.mock_data import user_agent
from tests.mock_data import wikipedia_api_request


class TestWikiFormatExtracts:
    def setup_method(self):
        self.wiki = wikipediaapi.Wikipedia(user_agent, "en")
        self.wiki._get = wikipedia_api_request(self.wiki)

    def test_title_before_fetching(self):
        page = self.wiki.page("Test_1")
        assert page.title == "Test_1"

    def test_pageid(self):
        page = self.wiki.page("Test_1")
        assert page.pageid == 4

    def test_title_after_fetching(self):
        page = self.wiki.page("Test_1")
        page._fetch("extracts")
        assert page.title == "Test 1"

    def test_summary(self):
        page = self.wiki.page("Test_1")
        assert page.summary == "Summary text"

    def test_section_count(self):
        page = self.wiki.page("Test_1")
        assert len(page.sections) == 5

    def test_top_level_section_titles(self):
        page = self.wiki.page("Test_1")
        assert [s.title for s in page.sections] == ["Section " + str(i + 1) for i in range(5)]

    def test_subsection_by_title(self):
        page = self.wiki.page("Test_1")
        section = page.section_by_title("Section 4")
        assert section is not None
        assert section.title == "Section 4"
        assert section.level == 1

    def test_subsection(self):
        page = self.wiki.page("Test_1")
        section = page.section_by_title("Section 4")
        assert section is not None
        assert section.title == "Section 4"
        assert section.text == ""
        assert len(section.sections) == 2

    def test_subsubsection(self):
        page = self.wiki.page("Test_1")
        section = page.section_by_title("Section 4.2.2")
        assert section is not None
        assert section.title == "Section 4.2.2"
        assert section.text == "Text for section 4.2.2"
        assert (
            repr(section)
            == "Section: Section 4.2.2 (3):\n" + "Text for section 4.2.2\n" + "Subsections (0):\n"
        )
        assert len(section.sections) == 0

    def test_text(self):
        page = self.wiki.page("Test_1")
        expected = (
            "Summary text\n\n"
            + "Section 1\n"
            + "Text for section 1\n\n"
            + "Section 1.1\n"
            + "Text for section 1.1\n\n"
            + "Section 1.2\n"
            + "Text for section 1.2\n\n"
            + "Section 2\n"
            + "Text for section 2\n\n"
            + "Section 3\n"
            + "Text for section 3\n\n"
            + "Section 4\n"
            + "Section 4.1\n"
            + "Text for section 4.1\n\n"
            + "Section 4.2\n"
            + "Text for section 4.2\n\n"
            + "Section 4.2.1\n"
            + "Text for section 4.2.1\n\n"
            + "Section 4.2.2\n"
            + "Text for section 4.2.2\n\n"
            + "Section 5\n"
            + "Text for section 5\n\n"
            + "Section 5.1\n"
            + "Text for section 5.1"
        )
        assert page.text == expected

    def test_text_and_summary_without_sections(self):
        page = self.wiki.page("No_Sections")
        self.maxDiff = None
        assert page.text == ("Summary text")
        assert page.summary == ("Summary text")

    def test_skipped_heading_levels_are_nested_below_lower_level(self):
        page = self.wiki.page("Test_Skipped_Levels")
        assert [s.title for s in page.sections] == ["A", "B"]
        section_a, section_b = page.sections
        # Two level-3 headings after a level-1 heading are siblings.
        assert [s.title for s in section_a.sections] == ["A.1", "A.2"]
        assert section_a.sections[0].sections == []
        # A level-3 heading after a level-4 one belongs to the level-1 heading.
        assert [s.title for s in section_b.sections] == ["B.1", "B.2"]
        assert section_b.sections[0].sections == []
        assert section_b.sections[1].text == "Text B.2"
