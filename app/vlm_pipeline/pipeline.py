"""Pipeline B: image -> vision-language model -> Receipt. Owner: (3)"""
from app.extraction.schema import Receipt


def run_vlm_pipeline(image_bytes: bytes) -> Receipt:
    # TODO (3): send the image + prompt to the VLM (API key from os.environ)
    #           and validate the answer as a Receipt
    return Receipt()  # placeholder so the API runs end to end
