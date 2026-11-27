"""Pipeline A: image -> preprocessing -> OCR -> LLM -> Receipt. Owners: (2) OCR, (4) LLM extraction"""
from app.extraction.schema import Receipt


def run_ocr_pipeline(image_bytes: bytes) -> Receipt:
    # TODO (2): preprocess the image (rotate, contrast) and run OCR -> text
    # TODO (4): send the OCR text to the LLM and validate the answer as a Receipt
    return Receipt()  # placeholder so the API runs end to end
