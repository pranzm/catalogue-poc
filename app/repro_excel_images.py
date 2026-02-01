
from openpyxl import load_workbook
import sys
import os

file_path = "/Users/pranjalmedhi/Desktop/Pet - PDF - Project/catalogue-poc/app/xls/Master File OG.xlsx"

print(f"Checking file: {file_path}")

try:
    print("--- Attempt 1: read_only=True, data_only=True (Current App Logic) ---")
    wb_ro = load_workbook(file_path, read_only=True, data_only=True)
    ws_ro = wb_ro.active
    images_ro = getattr(ws_ro, "_images", [])
    print(f"Images found in read_only mode: {len(images_ro)}")
    wb_ro.close()
except Exception as e:
    print(f"Error in read_only mode: {e}")

try:
    print("\n--- Attempt 2: read_only=False, data_only=True (Proposed Fix) ---")
    wb_rw = load_workbook(file_path, read_only=False, data_only=True)
    ws_rw = wb_rw.active
    images_rw = getattr(ws_rw, "_images", [])
    print(f"Images found in standard mode: {len(images_rw)}")
    if len(images_rw) > 0:
        print("First image info:", images_rw[0])
        print("Anchor:", getattr(images_rw[0], "anchor", "No anchor"))
    wb_rw.close()
except Exception as e:
    print(f"Error in standard mode: {e}")
