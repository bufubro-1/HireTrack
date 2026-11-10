"""Build synthetic PDFs in memory; no resume files are ever stored in the repo."""

import html

import pymupdf

LONG_EN = (
    "Synthetic Candidate Alpha. Senior backend developer with experience in Python, "
    "FastAPI and MongoDB. Built REST services, wrote automated tests and mentored "
    "junior engineers. Education: BSc in Computer Engineering. Skills: Python, "
    "FastAPI, MongoDB, Docker, Git. "
) * 3

LONG_TR = (
    "Sentetik Aday Beta. Python, FastAPI ve MongoDB deneyimi olan arka uç geliştirici. "
    "REST servisleri geliştirdi, otomatik testler yazdı. Eğitim: Bilgisayar "
    "Mühendisliği lisans. Beceriler: Python, FastAPI, MongoDB, Docker, Git. "
) * 3


def make_pdf(pages: list[str], *, password: str | None = None) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        # insert_htmlbox embeds a Unicode font; the built-in Latin-1 font would turn
        # Turkish characters such as ğ, ş and ı into "?".
        page.insert_htmlbox(
            pymupdf.Rect(40, 40, 555, 800),
            f"<p style='font-size:9pt'>{html.escape(text)}</p>",
        )
    if password:
        data = document.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw=password,
            user_pw=password,
        )
    else:
        data = document.tobytes()
    document.close()
    return data


def make_blank_pdf() -> bytes:
    """A PDF with a page but no text layer, like a scanned image."""
    document = pymupdf.open()
    document.new_page()
    data = document.tobytes()
    document.close()
    return data
