
from openpyxl import load_workbook
import sys

file_path = "/Users/pranjalmedhi/Desktop/Pet - PDF - Project/catalogue-poc/app/xls/Master File OG.xlsx"

def _normalize_cell(v):
    if v is None: return ""
    return str(v).strip()

def _normalize_key(k):
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in (k or "").strip())

def _has_product_data(row_dict):
    norm = { _normalize_key(k): (str(v).strip() if v is not None else "") for k, v in row_dict.items() }
    product_keys = {"product_type", "product", "product_name", "name"}
    code_keys = {"sap_code", "final_code", "master_code", "code"}
    desc_keys = {"description", "desc"}
    if any(norm.get(k) for k in product_keys): return True, "Match Product Key"
    if any(norm.get(k) for k in code_keys): return True, "Match Code Key"
    if any(norm.get(k) for k in desc_keys): return True, "Match Description Key"
    non_empty = [v for v in norm.values() if v]
    if len(non_empty) >= 3: return True, "Match 3+ Cells"
    return False, "No Match"

wb = load_workbook(file_path, read_only=False, data_only=True)
sheet = wb.active
rows = list(sheet.iter_rows())

# Find header (simulated)
header_row = None
header_idx = 0
for i, r in enumerate(rows):
    cleaned = [_normalize_cell(c.value) for c in r]
    if any(cleaned):
        header_row = cleaned
        header_idx = i
        break

headers = [h if h else f"col_{i}" for i, h in enumerate(header_row)]
print(f"Headers: {headers}")


for i, row_cells in enumerate(rows[header_idx + 1:], start=header_idx + 1):
    if i > 25: break # LIMIT to first few rows for speed
    
    vals = [_normalize_cell(c.value) for c in row_cells]
    if not any(vals): continue
    
    row_dict = {}
    for idx, cell in enumerate(row_cells):
        key = headers[idx] if idx < len(headers) else f"col_{idx}"
        row_dict[key] = _normalize_cell(cell.value)
    
    # Debug the normalization
    norm_debug = { _normalize_key(k): v for k, v in row_dict.items() if v }
    
    valid, reason = _has_product_data(row_dict)
    print(f"Row {i+1}: Valid={valid} ({reason})")
    print(f"   Keys found: {list(norm_debug.keys())}")
    print(f"   Sample Data: {vals[:3]}...")
 
