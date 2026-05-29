import re
import os
import fitz  # PyMuPDF

# Common DOI regex pattern
# Matches typical 10.xxxx/xxxxx format
DOI_PATTERN = r'\b(10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+)\b'

def extract_doi_from_text(text: str) -> str | None:
    """
    Extract the first DOI found in the given text string.
    """
    match = re.search(DOI_PATTERN, text)
    if match:
        return match.group(1)
    return None

def extract_dois_from_text(text: str) -> list[str]:
    """
    Extract all DOIs found in the given text string.
    """
    matches = re.findall(DOI_PATTERN, text)
    # Return unique DOIs while preserving order
    seen = set()
    return [m for m in matches if not (m in seen or seen.add(m))]

def extract_doi_from_pdf(pdf_path: str) -> str | None:
    """
    Extract DOI from the first few pages of a PDF file using PyMuPDF.
    """
    dois = extract_dois_from_pdf(pdf_path)
    return dois[0] if dois else None

def extract_dois_from_pdf(pdf_path: str) -> list[str]:
    """
    Extract all DOIs from the first few pages of a PDF file using PyMuPDF.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    all_dois = []
    try:
        doc = fitz.open(pdf_path)
        # Check first few pages, usually DOI is on the first page
        for page_num in range(min(2, len(doc))):
            page = doc.load_page(page_num)
            text = page.get_text()
            dois = extract_dois_from_text(text)
            all_dois.extend(dois)
        doc.close()
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
        return []
    
    # Return unique DOIs
    seen = set()
    return [m for m in all_dois if not (m in seen or seen.add(m))]

def get_doi_from_input(input_value: str) -> str | None:
    """
    Determine if input is a file path or direct DOI string/URL, and return the first DOI.
    """
    dois = get_dois_from_input(input_value)
    return dois[0] if dois else None

def get_dois_from_input(input_value: str) -> list[str]:
    """
    Determine if input is a file path or direct DOI string/URL, and return all DOIs found.
    """
    # 1. If it's a file path
    if os.path.isfile(input_value) and input_value.lower().endswith('.pdf'):
        return extract_dois_from_pdf(input_value)
    elif os.path.isfile(input_value):
        # Might be a text file containing DOIs (.csv, .txt, etc)
        try:
            with open(input_value, 'r', encoding='utf-8') as f:
                content = f.read()
            return extract_dois_from_text(content)
        except Exception as e:
            print(f"Error reading file {input_value}: {e}")
            return []
    
    # 2. If it's a direct string, try to find DOIs
    return extract_dois_from_text(input_value)
