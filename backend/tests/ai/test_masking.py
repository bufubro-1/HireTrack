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
