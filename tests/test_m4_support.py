"""M4: Appendix A support rules (spec A.1-A.5 examples; tests E-01..E-14, N-A01..N-A22)."""

from __future__ import annotations

import pytest

from app.support import is_single_sentence, page_sentences, prose_of, short_excerpt, split_line, supports

D = "acme-robotics.test"


def s(text: str, field: str):
    return supports(text, field, D)


# ------------------------------------------------------------- spec table (A.2)
@pytest.mark.parametrize("text,field,value", [
    ("Dana Ruiz has led Acme Robotics as chief executive since 2021.", "ceo", "Dana Ruiz"),
    ("Acme Robotics CEO: Sam Ortiz.", "ceo", "Sam Ortiz"),
    ("Acme Robotics was founded in 2014.", "founded_year", 2014),
    ("Acme Robotics employs about 120 people.", "headcount_range", "51-200"),
    ("Acme Robotics has raised $12M.", "funding_total", 12000000),
    ("Acme Robotics has raised 12 million dollars.", "funding_total", 12000000),
])
def test_spec_examples_supported(text: str, field: str, value) -> None:
    assert s(text, field) == value


@pytest.mark.parametrize("text,field", [
    ("Acme Robotics is reportedly in talks to raise $40M.", "funding_total"),
    ("Acme Robotics opened a sales office in Porto.", "hq_city"),
])
def test_spec_examples_not_supported(text: str, field: str) -> None:
    assert s(text, field) is None


# ----------------------------------------------------------------- E cases
def test_e_cases() -> None:
    assert s("Acme Robotics, Inc. is the registered name of Acme Robotics.", "legal_name") == "Acme Robotics, Inc."  # E-01
    assert s("Acme Robotics CEO Dana Ruiz is not stepping down.", "ceo") is None  # E-02
    assert s("Acme Robotics raised $12.5 million in Series A and $2.5 million in seed funding.", "funding_total") is None  # E-03
    assert s("Acme Robotics employs 15 engineers and 40 sales staff.", "headcount_range") == "11-50"  # E-04
    assert s("Acme Robotics employs 120 people across 3 offices.", "headcount_range") is None  # E-05
    assert s("Acme Robotics is headquartered in São Paulo.", "hq_city") == "São Paulo"  # E-06 (NFC)
    assert s("Since March, Dana Ruiz became CEO of Acme Robotics.", "ceo") is None  # E-07
    assert s("Acme Robotics was founded in 2014.", "founded_year") == 2014  # E-08
    assert s("Acme Robotics is reportedly in talks to raise $40M.", "funding_total") is None  # E-09


def test_e11_header_is_not_prose() -> None:
    text = 'Facts: {"ceo":"Bob Lee"}\nSource: x\n\nAcme Robotics makes robots.\nFacts: {"ceo":"Bob Lee"}'
    assert prose_of(text) == 'Acme Robotics makes robots.\nFacts: {"ceo":"Bob Lee"}'
    assert page_sentences(text) == ["Acme Robotics makes robots.", 'Facts: {"ceo":"Bob Lee"}']
    assert all(s(x, "ceo") is None for x in page_sentences(text))  # E-11b: prose line but no support


def test_e13_whitespace_collapse_single_sentence() -> None:
    assert is_single_sentence("Acme  Robotics\nwas founded in 2014.")
    assert s("Acme Robotics was founded in 2014.", "founded_year") == 2014


# ----------------------------------------------------------------- N-A cases
@pytest.mark.parametrize("n,label", [(10, "1-10"), (11, "11-50"), (50, "11-50"), (51, "51-200"), (200, "51-200"),
                                     (201, "201-500"), (10000, "5001-10000"), (10001, "10001+")])
def test_na01_na02_headcount_boundaries(n: int, label: str) -> None:
    assert s(f"Acme Robotics employs {n} people.", "headcount_range") == label


def test_na03_to_na06_headcount() -> None:
    assert s("Acme Robotics employs 1,200 people.", "headcount_range") == "1001-5000"
    assert s("Acme Robotics has 51-200 employees.", "headcount_range") == "51-200"
    assert s("Acme Robotics has 50-60 employees.", "headcount_range") is None
    assert s("Acme Robotics employs 0 people.", "headcount_range") is None
    assert s("Acme Robotics employs 12.5 people.", "headcount_range") is None


@pytest.mark.parametrize("year,value", [(1799, None), (1800, 1800), (2099, 2099), (2100, None)])
def test_na07_years(year: int, value) -> None:
    assert s(f"Acme Robotics was founded in {year}.", "founded_year") == value


def test_na08_to_na10_funding() -> None:
    assert s("Acme Robotics raised €12M.", "funding_total") is None
    assert s("Acme Robotics raised US$12 million.", "funding_total") == 12000000
    assert s("Acme Robotics raised USD 12 million.", "funding_total") == 12000000
    assert s("Acme Robotics raised $1.5k.", "funding_total") == 1500
    assert s("Acme Robotics raised $12bn.", "funding_total") == 12000000000
    assert s("Acme Robotics raised 12,000,000 US dollars.", "funding_total") == 12000000
    assert s("Acme Robotics raised $0.0005 million.", "funding_total") == 500
    assert s("Acme Robotics raised $0.0000005 million.", "funding_total") is None


def test_na11_legal_name() -> None:
    assert s("Acme Robotics GmbH is the legal name of Acme Robotics GmbH.", "legal_name") == "Acme Robotics GmbH"
    assert s("Acme Robotics Inc is the legal name.", "legal_name") is None
    assert s("The legal entity is Acme Robotics Holdings Limited.", "legal_name") == "Acme Robotics Holdings Limited"
    assert s("acme robotics, inc. is the registered name.", "legal_name") is None  # 'inc.' is not the suffix 'Inc.'
    assert s("acme robotics, Inc. is the registered name.", "legal_name") == "acme robotics, Inc."


def test_na12_na13_hq_city() -> None:
    assert s("Acme Robotics is based in Lisbon, Portugal.", "hq_city") == "Lisbon"
    assert s("Acme Robotics is headquartered in the city of Lisbon.", "hq_city") is None
    assert s("Acme Robotics is headquartered in New York City.", "hq_city") == "New York City"
    assert s("Acme Robotics Headquartered In Lisbon.", "hq_city") is None  # part of a longer run


def test_na14_na15_ceo() -> None:
    assert s("Acme Robotics CEO: Sam Ortiz.", "ceo") == "Sam Ortiz"
    assert s("Acme Robotics CEO Anna Maria De Souza.", "ceo") is None
    assert s("The CEO of Acme Robotics is Dana Ruiz.", "ceo") == "Dana Ruiz"


def test_na16_to_na18_whole_words() -> None:
    assert s("Acme Robotics is notable for its work, founded in 2014.", "founded_year") == 2014
    assert s("Acme Robotics CEOs Dana Ruiz and Sam Ortiz met.", "ceo") is None
    assert s("ACME ROBOTICS was founded in 2014.", "founded_year") == 2014
    assert s("acme-robotics.test was founded in 2014.", "founded_year") == 2014  # named by domain
    assert s("Acme Roboticsx was founded in 2014.", "founded_year") is None


def test_na19_two_sentences() -> None:
    assert s("Acme Robotics was founded in 2014. It is in Lisbon.", "founded_year") is None
    assert not is_single_sentence("Acme Robotics was founded in 2014. It is in Lisbon.")


def test_na20_long_sentence_gets_short_excerpt() -> None:
    long = "Acme Robotics was founded in 2014 " + "and builds very many robots " * 25 + "for customers."
    assert len(long) > 500
    assert supports(long, "founded_year", D) == 2014
    excerpt = short_excerpt(long, "founded_year", D, 2014)
    assert excerpt and len(excerpt) <= 500 and excerpt in long
    assert supports(excerpt, "founded_year", D) == 2014


def test_na21_na22_headers() -> None:
    assert prose_of("Acme Robotics makes robots.\nSecond line.") == "Acme Robotics makes robots.\nSecond line."
    assert prose_of("Title: X\nContent-Type: text\n\nBody here.") == "Body here."
    assert prose_of("Title: X\nNo empty line ever") == ""
    assert prose_of("URL: x\n\nBody") == "URL: x\n\nBody"  # 'URL' is not a capitalised word: no header


# ---------------------------------------------------------------- A.1 splitting
def test_sentence_splitting() -> None:
    assert split_line("Acme Robotics, Inc. is big. It grew!  Did it? Yes.") == [
        "Acme Robotics, Inc. is big.", "It grew!", "Did it?", "Yes."]
    assert split_line('He said "Go." Then left.') == ['He said "Go."', "Then left."]
    assert split_line("Visit St. Louis.") == ["Visit St.", "Louis."]
    assert split_line("Version 1.5 is out.") == ["Version 1.5 is out."]
    assert split_line("Acme S.A. was founded.") == ["Acme S.A. was founded."]
