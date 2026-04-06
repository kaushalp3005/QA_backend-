"""
COA Data Extraction Service
Extracts vendor name, lot/batch number, and item name from uploaded COA documents
"""
import re
import logging
from typing import Dict, Optional
import PyPDF2
import io

logger = logging.getLogger(__name__)

class COAExtractor:
    """Extract key information from COA documents"""
    
    # Patterns for batch/lot number
    BATCH_PATTERNS = [
        r'batch\s*(?:no\.?|number|#)?\s*:?\s*([A-Z0-9\-/]+)',
        r'lot\s*(?:no\.?|number|#)?\s*:?\s*([A-Z0-9\-/]+)',
        r'batch\s*:?\s*([A-Z0-9\-/]+)',
        r'lot\s*:?\s*([A-Z0-9\-/]+)',
        r'b\.?no\.?\s*:?\s*([A-Z0-9\-/]+)',
        r'l\.?no\.?\s*:?\s*([A-Z0-9\-/]+)',
    ]
    
    # Patterns for product/item name
    PRODUCT_PATTERNS = [
        # Look for product name in headers/titles (before botanical name)
        r'(?:^|\n)\s*([A-Z][A-Z\s\-&]{5,50})\s*\n.*?batch',
        r'product\s*(?:name)?\s*:?\s*([A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg|exp)',
        r'(?:^|\n)\s*([A-Z][A-Z\s\-&()]{5,50})\s*\n.*?botanical',
        r'item\s*(?:name)?\s*:?\s*([A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg)',
        r'botanical\s*name\s*:?\s*([A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg)',
        r'product\s*:?\s*([A-Z][A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg)',
    ]
    
    def extract_from_pdf(self, file_content: bytes) -> Dict[str, Optional[str]]:
        """
        Extract vendor name, lot/batch number, and item name from PDF
        
        Returns:
            Dict with keys: vendor_name, lot_batch_number, item_name
        """
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract text from first page (COA header usually on first page)
            if len(pdf_reader.pages) == 0:
                logger.warning("PDF has no pages")
                return self._empty_result()
            
            first_page = pdf_reader.pages[0]
            text = first_page.extract_text()
            
            if not text:
                logger.warning("Could not extract text from PDF")
                return self._empty_result()
            
            logger.info(f"Extracted text length: {len(text)}")
            
            return self._extract_from_text(text)
            
        except Exception as e:
            logger.error(f"Error extracting from PDF: {str(e)}")
            return self._empty_result()
    
    def extract_from_image(self, file_content: bytes) -> Dict[str, Optional[str]]:
        """
        Extract data from image using OCR (if available)
        For now, returns empty - can be extended with OCR libraries
        """
        logger.info("Image extraction not yet implemented")
        return self._empty_result()
    
    def _extract_from_text(self, text: str) -> Dict[str, Optional[str]]:
        """Extract structured data from text content"""
        
        # Clean and normalize text
        text_upper = text.upper()
        
        # Extract vendor name (usually in header/title - first few lines)
        vendor_name = self._extract_vendor_name(text)
        
        # Extract lot/batch number
        lot_batch = self._extract_batch_number(text_upper)
        
        # Extract product/item name
        item_name = self._extract_product_name(text)
        
        result = {
            'vendor_name': vendor_name,
            'lot_batch_number': lot_batch,
            'item_name': item_name
        }
        
        logger.info(f"Extraction result: {result}")
        return result
    
    def _extract_vendor_name(self, text: str) -> Optional[str]:
        """
        Extract vendor name from document header/title
        Usually appears in first 5 lines
        """
        try:
            lines_all = text.split('\n')
            # Find COA header marker; vendor is typically before this
            header_markers = ['CERTIFICATE', 'ANALYSIS', 'COA']
            cut_index = None
            for i, raw in enumerate(lines_all[:60]):
                up = raw.strip().upper()
                if any(m in up for m in header_markers):
                    cut_index = i
                    break

            if cut_index is None:
                lines = lines_all[:30]
            else:
                lines = lines_all[:max(1, cut_index)]

            # Heuristics to avoid picking address/contact lines
            address_keywords = [
                'ROAD', 'RD', 'STREET', 'ST.', 'SECTOR', 'PHASE', 'PLOT', 'AREA', 'FLOOR',
                'FLAT', 'BUILDING', 'BLDG', 'BLOCK', 'NEAR', 'OPP', 'TALUKA', 'DIST', 'DISTRICT',
                'PIN', 'PINCODE', 'ZIP', 'PHONE', 'MOBILE', 'TEL', 'EMAIL', 'WEBSITE', 'WWW',
                'FAX', 'GST', 'PAN', 'NO.', 'SHOP', 'ADD', 'ADDRESS', 'WORKS', 'FACTORY', 'PARK',
                'ESTATE', 'INDUSTRIAL', 'LANE', 'MARG', 'NAGAR', 'HIGHWAY', 'GIDC', 'MIDC', 'INDIA'
            ]

            # Company indicators to positively identify a vendor line
            company_keywords = [
                'ENTERPRISE', 'ENTERPRISES', 'INDUSTRIES', 'INDUSTRY', 'COMPANY', 'CO.', 'INC',
                'LTD', 'PVT', 'PRIVATE', 'LIMITED', 'CORP', 'LLC', 'LLP', 'IMPEX', 'EXPORT',
                'IMPORT', 'TRADERS', 'FOODS', 'FOOD', 'CHEM', 'CHEMICAL', 'LABORATORIES', 'LABS',
                'HERBALS', 'NATURALS', 'PHARMA', 'ORGANICS', 'SPICES', 'MILLS'
            ]

            # Negative indicators for headers/sections, to avoid picking them
            header_exclude = ['CERTIFICATE', 'ANALYSIS', 'COA', 'BATCH', 'LOT', 'BOTANICAL', 'PRODUCT']

            # Terms typical of product names; avoid treating these as vendor
            product_terms = [
                'POWDER', 'SEED', 'EXTRACT', 'LEAF', 'ROOT', 'OIL', 'CAPSULE', 'CAPSULES', 'TABLET', 'TABLETS',
                'HERB', 'HERBAL', 'HUSK', 'GRANULE', 'GRANULES', 'SPICE', 'SPICES', 'FLAKE', 'FLAKES',
                'PSYLLIUM', 'TURMERIC', 'GINGER', 'PEPPER', 'CUMIN', 'FENUGREEK', 'BOSWELLIA', 'ASHWAGANDHA', 'MORINGA'
            ]

            # Marketing/tagline and certification keywords to exclude
            slogan_keywords = [
                'CONSULTING', 'OUTSOURCE', 'SUPPLY', 'SERVICE', 'SERVICES',
                'CERTIFIED', 'QUALITY', 'MANAGEMENT', 'SYSTEM', 'ISO', '9001', '14001', '22000',
                'GMP', 'HALAL', 'KOSHER'
            ]

            def score_line(raw: str, pos: int) -> Optional[tuple]:
                line = raw.strip()
                if len(line) < 3:
                    return None
                upper = line.upper()

                # Exclude obvious non-name lines
                if any(h in upper for h in header_exclude):
                    return None
                if '@' in line or 'WWW' in upper:
                    return None
                # Exclude lines that look like taglines/marketing rows
                if '|' in line:
                    return None

                # Penalize lines with many digits or punctuation (addresses)
                digits = sum(ch.isdigit() for ch in line)
                if digits >= max(3, len(line) // 5):
                    return None
                if any(kw in upper for kw in address_keywords):
                    return None

                # Exclude lines containing strong product terms (likely product, not vendor)
                if any(pt in upper for pt in product_terms):
                    return None

                # Exclude lines containing marketing/certification slogan keywords
                if any(sk in upper for sk in slogan_keywords):
                    return None

                # Base score with earlier lines weighted higher
                score = max(0, 100 - pos * 5)

                # Prefer lines with company indicators
                if any(kw in upper for kw in company_keywords):
                    score += 80

                # Prefer all-caps multi-word names
                if upper == line and len(line.split()) >= 2:
                    score += 30

                # Prefer reasonable length and word count
                words = line.split()
                if 2 <= len(words) <= 6:
                    score += 10
                if 8 <= len(line) <= 40:
                    score += 10

                cleaned = re.sub(r'[^\w\s\-&.,()]', '', line).strip()
                if len(cleaned) <= 2:
                    return None
                return (score, cleaned)

            # Prefer the FIRST reasonable heading-like line
            def is_heading_candidate(raw: str) -> Optional[str]:
                sc = score_line(raw, 0)  # reuse filters, ignore position for now
                if not sc:
                    return None
                text = sc[1]
                up = text.upper()
                # strong heading signals
                if any(kw in up for kw in company_keywords):
                    return text
                if up == text and len(text.split()) >= 2:
                    return text
                return None

            for raw in lines:
                cand = is_heading_candidate(raw)
                if cand:
                    logger.info(f"Detected vendor by first heading: {cand}")
                    return cand

            # Fallback to best score if no first heading found
            scored: list[tuple[int, str]] = []
            for i, raw in enumerate(lines):
                sc = score_line(raw, i)
                if sc:
                    scored.append(sc)

            if scored:
                scored.sort(key=lambda x: x[0], reverse=True)
                vendor = scored[0][1]
                logger.info(f"Detected vendor by scoring: {vendor}")
                return vendor

            # Fallback: previous simple heuristics
            candidates_with_keyword = []
            candidates_all_caps = []
            for raw in lines:
                line = raw.strip()
                if len(line) < 3:
                    continue
                upper = line.upper()
                if any(kw in upper for kw in address_keywords) or any(h in upper for h in header_exclude):
                    continue
                if any(kw in upper for kw in company_keywords):
                    cleaned = re.sub(r'[^\w\s\-&.,()]', '', line).strip()
                    if len(cleaned) > 2:
                        candidates_with_keyword.append(cleaned)
                        continue
                if upper == line and len(line.split()) >= 2 and len(line) >= 6:
                    cleaned = re.sub(r'[^\w\s\-&.,()]', '', line).strip()
                    if len(cleaned) > 2:
                        candidates_all_caps.append(cleaned)

            if candidates_with_keyword:
                vendor = candidates_with_keyword[0]
                logger.info(f"Found vendor name with keyword: {vendor}")
                return vendor

            if candidates_all_caps:
                vendor = candidates_all_caps[0]
                logger.info(f"Found vendor name (all caps): {vendor}")
                return vendor

            # Fallback: first substantial, non-COA header line that doesn't look like address
            for raw in lines:
                line = raw.strip()
                upper = line.upper()
                if len(line) > 5 and not any(upper.startswith(p) for p in ('CERTIFICATE', 'COA', 'ANALYSIS')):
                    if any(kw in upper for kw in address_keywords):
                        continue
                    vendor = re.sub(r'[^\w\s\-&.,()]', '', line).strip()
                    if len(vendor) > 2:
                        logger.info(f"Using first substantial non-address line as vendor: {vendor}")
                        return vendor
                        
        except Exception as e:
            logger.error(f"Error extracting vendor name: {str(e)}")
        
        return None
    
    def _extract_batch_number(self, text: str) -> Optional[str]:
        """Extract batch/lot number using regex patterns"""
        try:
            for pattern in self.BATCH_PATTERNS:
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    batch = match.group(1).strip()
                    logger.info(f"Found batch number: {batch}")
                    return batch
        except Exception as e:
            logger.error(f"Error extracting batch number: {str(e)}")
        
        return None
    
    def _extract_product_name(self, text: str) -> Optional[str]:
        """Extract product/item name using regex patterns"""
        try:
            # 1) Prefer Botanical name when present
            botanical_pattern = r'botanical\s*name\s*:?-?\s*([A-Za-z0-9\s\-,()/]+?)\s*(?:\n|other|mfg|exp|cas|batch|lot)'
            match = re.search(botanical_pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if match:
                product = match.group(1).strip()
                product = re.sub(r'\s+', ' ', product)
                product = product.rstrip(',:;-')
                if len(product) > 2:
                    logger.info(f"Found product name (botanical preferred): {product}")
                    return product

            # First try explicit product patterns
            explicit_patterns = [
                r'product\s*(?:name)?\s*:?\s*([A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg|exp)',
                r'item\s*(?:name)?\s*:?\s*([A-Za-z0-9\s\-,()]+?)(?:\n|batch|lot|mfg)',
            ]
            
            for pattern in explicit_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
                if match:
                    product = match.group(1).strip()
                    product = re.sub(r'\s+', ' ', product)
                    product = product.rstrip(',:;-')
                    if len(product) > 2:
                        logger.info(f"Found product name (explicit): {product}")
                        return product
            
            # 2) Look for all-caps product name between header and batch
            lines = text.split('\n')
            in_header = True
            found_coa = False
            
            for i, line in enumerate(lines):
                line = line.strip()
                
                # Skip until we find COA/Certificate marker
                if not found_coa:
                    if any(keyword in line.upper() for keyword in ['CERTIFICATE', 'ANALYSIS', 'COA']):
                        found_coa = True
                    continue
                
                # Skip empty lines
                if not line:
                    continue
                
                # Stop at batch/lot
                if re.search(r'batch|lot|mfg|exp', line, re.IGNORECASE):
                    break
                
                # Look for all-caps product name (likely product title)
                # Should be substantial (at least 3 words or 10 chars)
                if line.isupper() and (len(line.split()) >= 3 or len(line) >= 10):
                    # Skip if it's likely a company name or header
                    skip_keywords = ['ENTERPRISE', 'COMPANY', 'CERTIFIED', 'ISO', 'CONSULTING']
                    if not any(kw in line for kw in skip_keywords):
                        product = re.sub(r'[^\w\s\-&.,()]', '', line)
                        product = product.strip()
                        if len(product) > 2:
                            logger.info(f"Found product name (header): {product}")
                            return product
            
            # 3) As a final fallback, try a looser botanical capture
            match = re.search(r'botanical\s*:?\s*([A-Za-z0-9\s\-,()/]+)', text, re.IGNORECASE)
            if match:
                product = match.group(1).strip()
                product = re.sub(r'\s+', ' ', product)
                product = product.rstrip(',:;-')
                if len(product) > 2:
                    logger.info(f"Found product name (botanical fallback): {product}")
                    return product
                    
        except Exception as e:
            logger.error(f"Error extracting product name: {str(e)}")
        
        return None
    
    def _empty_result(self) -> Dict[str, Optional[str]]:
        """Return empty extraction result"""
        return {
            'vendor_name': None,
            'lot_batch_number': None,
            'item_name': None
        }
