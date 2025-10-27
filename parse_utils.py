# parse_utils.py
import io
from PyPDF2 import PdfReader
import docx

def extract_text_from_pdf(path):
    text = []
    reader = PdfReader(path)
    for page in reader.pages:
        text.append(page.extract_text() or "")
    return "\n".join(text)

def extract_text_from_docx(path):
    doc = docx.Document(path)
    return "\n".join([p.text for p in doc.paragraphs])

def extract_text(path):
    if path.lower().endswith(".pdf"):
        return extract_text_from_pdf(path)
    elif path.lower().endswith((".docx",".doc")):
        return extract_text_from_docx(path)
    else:
        return ""
