"""
Generate a PDF version of the synthetic chart so the PDF-upload path can be
demoed. Run once:  python sample_data/make_pdf.py
"""

from pathlib import Path

import fitz  # PyMuPDF

HERE = Path(__file__).resolve().parent
TXT = HERE / "synthetic_chart.txt"
PDF = HERE / "synthetic_chart.pdf"


def main() -> None:
    text = TXT.read_text(encoding="utf-8")
    doc = fitz.open()
    page = doc.new_page()
    # insert_textbox wraps text within a margin box
    rect = fitz.Rect(54, 54, page.rect.width - 54, page.rect.height - 54)
    page.insert_textbox(rect, text, fontname="helv", fontsize=10, lineheight=1.3)
    doc.save(PDF)
    doc.close()
    print(f"Wrote {PDF}")


if __name__ == "__main__":
    main()
