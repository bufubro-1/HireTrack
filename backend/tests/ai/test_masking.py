import pytest

from app.ai.masking import mask_identifiers

# Synthetic values only. 10000000146 is a checksum-valid T.C. kimlik no format sample.


def test_email_phone_url_are_masked_and_counted():
    text = "Mail: ayse@example.com Tel: +90 532 000 00 00 Web: https://example.com/in/ayse"
    result = mask_identifiers(text)
    assert "ayse@example.com" not in result.text
    assert "532" not in result.text
    assert "example.com/in" not in result.text
    assert result.counts == {"email": 1, "url": 1, "phone": 1}


def test_valid_tckn_is_masked_but_random_eleven_digits_are_not():
    masked = mask_identifiers("TC: 10000000146")
    assert "[KIMLIK-NO]" in masked.text
    assert masked.counts == {"national_id": 1}
    # An 11-digit number that fails the checksum is not a national_id. The phone
    # rule may still mask it: over-masking is the safe direction for privacy.
    other = mask_identifiers("Order number 12345678901")
    assert "national_id" not in other.counts


def test_iban_is_masked():
    result = mask_identifiers("IBAN: TR33 0006 1005 1978 6457 8413 26")
    assert "[IBAN]" in result.text
    assert result.counts.get("iban") == 1


def test_plain_years_and_skills_are_not_masked():
    text = "Python 2019-2023, 5 years experience, built 12 services"
    result = mask_identifiers(text)
    assert result.text == text
    assert result.counts == {}


def test_counts_never_contain_values():
    result = mask_identifiers("a@b.co c@d.co")
    assert all(isinstance(v, int) for v in result.counts.values())


# --- employment date ranges are not phone numbers (#99) ------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "01.2019 - 03.2021",
        "01.2019-2021",
        "01/2019 - 03/2021",
        "2019.01 - 2021.03",
        "03.03.2019 - 04.05.2021",
        "01.2019 – 03.2021",
        "(2015 - 2018) 2019",
        "2018 - 2021\n2022 - 2024",
        "2016-2018 2019-2022",
        "2012-2014, 01.2015 - 12.2018",
        "Backend developer 01.2019 - 03.2021 (2 yıl)",
        "Backend developer 01.2019 - 03.2021 - 2 years",
        "2019 - 2021 | 06.2021 - 07.2023",
        # a range after a range on the same line, with either dash
        "01.2016-12.2018 01.2019-03.2021",
        "01.2016 – 12.2018 01.2019-03.2021",
        # digits on the line above do not matter
        "Projeler: 12\n01.2019 - 03.2021",
    ],
)
def test_employment_date_ranges_survive_masking(text):
    result = mask_identifiers(text)
    assert result.text == text
    assert result.counts == {}


@pytest.mark.parametrize(
    "number",
    [
        "+90 532 000 00 00",
        "0532 000 00 00",
        "05320000000",
        "(0212) 000 00 00",
        "+90 (532) 000-00-00",
        "0090 532 000 0000",
        "532-000-0000",
        # digits that contain something shaped like a year range are still one number
        "+90 532 2019-2021",
        "0532 2019 - 2021",
        "(532) 2019-2021",
        # not a range: reversed years, or years outside the accepted window
        "2021-2019-2018",
        "1111-2222 3333",
        # shaped like a range only when cut out of longer digits
        "+2019-2021 532",
        "530/2019-2021 000",
        "2019-2021.456 789",
        "2019-2021-4567",
        "2019-2021-2025",
    ],
)
def test_numbers_that_are_not_date_ranges_are_still_masked(number):
    result = mask_identifiers(f"Tel: {number}")
    assert result.text.endswith("[TELEFON]")
    assert result.counts == {"phone": 1}


@pytest.mark.parametrize(
    "text",
    [
        "2019 - 2021 +90 532 000 00 00",
        "2019 - 2021, 0532 000 00 00",
        "2019 - 2021\n0532 000 00 00",
        "0532 000 00 00 | 01.2019 - 03.2021",
    ],
)
def test_a_phone_next_to_a_date_range_is_masked_and_the_range_kept(text):
    result = mask_identifiers(text)
    assert "000 00 00" not in result.text
    assert "2019" in result.text and "2021" in result.text
    assert result.counts == {"phone": 1}
