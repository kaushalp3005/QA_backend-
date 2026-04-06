import base64
import io
import json
import logging
import os
from typing import Dict, Optional

from openai import OpenAI
import re

try:
    import fitz  # PyMuPDF
except Exception:  # pragma: no cover
    fitz = None

logger = logging.getLogger(__name__)


class OpenAICOAExtractor:
    """Use OpenAI (Vision + Text) to OCR and extract COA fields"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.client = OpenAI(api_key=self.api_key)

    def _prompt(self) -> str:
        return (
            "You are an expert at reading Certificates of Analysis (COA). "
            "Extract the following fields if present and return STRICT JSON with keys: "
            "vendor_name, lot_batch_number, item_name.\n"
            "- vendor_name: Name of the company issuing the COA (avoid taglines, addresses).\n"
            "- lot_batch_number: The batch or lot number (e.g., 'Batch No. PH270702').\n"
            "- item_name: Product or botanical name (prefer a clear product title; if both, botanical is acceptable).\n"
            "Return only a JSON object without code fences."
        )

    def _safe_parse_json(self, text: str) -> Dict[str, Optional[str]]:
        try:
            data = json.loads(text)
            result = {
                "vendor_name": data.get("vendor_name"),
                "lot_batch_number": data.get("lot_batch_number"),
                "item_name": data.get("item_name"),
            }
            return self._sanitize_result(result)
        except Exception:
            logger.warning("OpenAI response was not JSON. Attempting heuristic parse.")
            return {"vendor_name": None, "lot_batch_number": None, "item_name": None}

    def _sanitize_result(self, result: Dict[str, Optional[str]]) -> Dict[str, Optional[str]]:
        slogans = [
            'CONSULTING', 'OUTSOURCE', 'SUPPLY', 'SERVICE', 'SERVICES',
            'CERTIFIED', 'QUALITY', 'MANAGEMENT', 'SYSTEM', 'ISO', '9001', '14001', '22000',
            'GMP', 'HALAL', 'KOSHER'
        ]
        def clean_vendor(v: Optional[str]) -> Optional[str]:
            if not v:
                return None
            v2 = v.strip()
            up = v2.upper()
            if '|' in v2:
                return None
            if any(s in up for s in slogans):
                return None
            # too many digits -> likely address/code, not vendor
            if sum(ch.isdigit() for ch in v2) >= max(3, len(v2) // 5):
                return None
            # Clean trailing punctuation
            v2 = re.sub(r"[\s,:;\-]+$", "", v2)
            return v2 if len(v2) >= 3 else None
        result["vendor_name"] = clean_vendor(result.get("vendor_name"))
        return result

    def extract_from_text(self, text: str) -> Dict[str, Optional[str]]:
        try:
            resp = self.client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": self._prompt()},
                            {"type": "input_text", "text": f"COA TEXT:\n{text}"},
                        ],
                    }
                ],
                temperature=0,
            )
            out_text = resp.output_text
            return self._safe_parse_json(out_text)
        except Exception as e:  # pragma: no cover
            logger.error(f"OpenAI text extraction error: {e}")
            return {"vendor_name": None, "lot_batch_number": None, "item_name": None}

    def _pdf_first_page_png(self, file_content: bytes) -> Optional[bytes]:
        if not fitz:
            return None
        try:
            doc = fitz.open(stream=file_content, filetype="pdf")
            if doc.page_count == 0:
                return None
            page = doc.load_page(0)
            pix = page.get_pixmap(dpi=200)
            return pix.tobytes("png")
        except Exception as e:
            logger.error(f"PyMuPDF render error: {e}")
            return None

    def extract_from_imagebytes(self, image_bytes: bytes, mime: str = "image/png") -> Dict[str, Optional[str]]:
        try:
            b64 = base64.b64encode(image_bytes).decode("utf-8")
            data_url = f"data:{mime};base64,{b64}"
            resp = self.client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": self._prompt()},
                            {"type": "input_image", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                temperature=0,
            )
            out_text = resp.output_text
            return self._safe_parse_json(out_text)
        except Exception as e:  # pragma: no cover
            logger.error(f"OpenAI image extraction error: {e}")
            return {"vendor_name": None, "lot_batch_number": None, "item_name": None}

    def extract_from_pdf(self, file_content: bytes, fallback_text: Optional[str] = None) -> Dict[str, Optional[str]]:
        # Prefer vision OCR on rendered first page; if unavailable, use text to LLM
        png = self._pdf_first_page_png(file_content)
        if png:
            data = self.extract_from_imagebytes(png, mime="image/png")
            if any(data.values()):
                return self._sanitize_result(data)
        if fallback_text:
            return self.extract_from_text(fallback_text)
        return {"vendor_name": None, "lot_batch_number": None, "item_name": None}
