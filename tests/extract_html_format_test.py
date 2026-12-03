import time

import wikipediaapi
from tests.mock_data import user_agent
from tests.mock_data import wikipedia_api_request


class TestHtmlFormatExtracts:
    def setup_method(self):
        self.wiki = wikipediaapi.Wikipedia(
            user_agent, "en", extract_format=wikipediaapi.ExtractFormat.HTML
        )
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
        assert page.summary == "<p><b>Summary</b> text\n\n</p>"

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

    def test_subsection_by_title_with_multiple_spans(self):
        page = self.wiki.page("Test_1")
        section = page.section_by_title("Section 5")
        assert section is not None
        assert section.title == "Section 5"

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
        assert section.text == "<p><b>Text for section 4.2.2</b>\n\n\n</p>"
        assert (
            repr(section)
            == "Section: Section 4.2.2 (3):\n"
            + "<p><b>Text for section 4.2.2</b>\n\n\n</p>\n"
            + "Subsections (0):\n"
        )
        assert len(section.sections) == 0

    def test_subsection_by_title_return_last(self):
        page = self.wiki.page("Test_Nested")
        section = page.section_by_title("Subsection B")
        assert section is not None
        assert section.title == "Subsection B"
        assert section.text == "<p><b>Text for section 3.B</b>\n\n\n</p>"
        assert len(section.sections) == 0

    def test_subsections_by_title(self):
        page = self.wiki.page("Test_Nested")
        sections = page.sections_by_title("Subsection B")
        assert len(sections) == 3
        assert [s.text for s in sections] == [
            "<p><b>Text for section 1.B</b>\n\n\n</p>",
            "<p><b>Text for section 2.B</b>\n\n\n</p>",
            "<p><b>Text for section 3.B</b>\n\n\n</p>",
        ]

    def test_text(self):
        page = self.wiki.page("Test_1")
        expected = (
            "<p><b>Summary</b> text\n\n</p>\n\n"
            + "<h2>Section 1</h2>\n"
            + "<p>Text for section 1</p>\n\n"
            + "<h3>Section 1.1</h3>\n"
            + "<p><b>Text for section 1.1</b>\n\n\n</p>\n\n"
            + "<h3>Section 1.2</h3>\n"
            + "<p><b>Text for section 1.2</b>\n\n\n</p>\n\n"
            + "<h2>Section 2</h2>\n"
            + "<p><b>Text for section 2</b>\n\n\n</p>\n\n"
            + "<h2>Section 3</h2>\n"
            + "<p><b>Text for section 3</b>\n\n\n</p>\n\n"
            + "<h2>Section 4</h2>\n"
            + "<h3>Section 4.1</h3>\n"
            + "<p><b>Text for section 4.1</b>\n\n\n</p>\n\n"
            + "<h3>Section 4.2</h3>\n"
            + "<p><b>Text for section 4.2</b>\n\n\n</p>\n\n"
            + "<h4>Section 4.2.1</h4>\n"
            + "<p><b>Text for section 4.2.1</b>\n\n\n</p>\n\n"
            + "<h4>Section 4.2.2</h4>\n"
            + "<p><b>Text for section 4.2.2</b>\n\n\n</p>\n\n"
            + "<h2>Section 5</h2>\n"
            + "<p><b>Text for section 5</b>\n\n\n</p>\n\n"
            + "<h3>Section 5.1</h3>\n"
            + "<p>Text for section 5.1\n\n\n</p>"
        )
        assert page.text == expected

    def test_with_erroneous_edit(self):
        page = self.wiki.page("Test_Edit")
        self.maxDiff = None
        section = page.section_by_title("Section with Edit")
        assert section is not None
        assert section.title == "Section with Edit"
        expected = (
            "<p><b>Summary</b> text\n\n</p>\n\n"
            + "<h2>Section 1</h2>\n"
            + "<p>Text for section 1</p>\n\n"
            "<h3>Section with Edit</h3>\n" + "<p>Text for section with edit\n\n\n</p>"
        )
        assert page.text == expected

    def test_h1_heading_is_not_its_own_subsection(self):
        page = self.wiki.page("Test_H1")
        assert [s.title for s in page.sections] == ["Heading 1"]
        heading = page.sections[0]
        assert heading.level == 0
        assert [s.title for s in heading.sections] == ["Heading 1.1", "Heading 1.2"]
        assert "<p>Text 1.2</p>" in page.text
        assert "Heading 1.2" in repr(heading)

    def test_skipped_heading_levels_are_nested_below_lower_level(self):
        page = self.wiki.page("Test_Skipped_Levels")
        assert [s.title for s in page.sections] == ["A", "B"]
        section_a, section_b = page.sections
        # Two <h4> after an <h2> are siblings, not nested in each other.
        assert [s.title for s in section_a.sections] == ["A.1", "A.2"]
        assert section_a.sections[0].sections == []
        # An <h4> after an <h5> belongs to the preceding <h2>.
        assert [s.title for s in section_b.sections] == ["B.1", "B.2"]
        assert section_b.sections[0].sections == []
        assert section_b.sections[1].text == "<p>Text B.2</p>"

    def test_unclosed_heading_is_parsed_quickly(self):
        page = self.wiki.page("Test_Unclosed_Heading")
        started = time.monotonic()
        assert page.sections == []
        # Backtracking in the heading pattern used to take several seconds here.
        assert time.monotonic() - started < 1
        assert page.summary == "<p>Summary</p>\n<h2>"

    def test_heading_padded_with_spaces(self):
        page = self.wiki.page("Test_Padded_Heading")
        assert [s.title for s in page.sections] == ["Padded"]
        assert page.summary == "<p>Summary</p>"
        assert page.sections[0].text == "<p>Text</p>"
