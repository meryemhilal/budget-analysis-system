"""Temporary script to analyze the Excel file structure."""
import pandas as pd
import os
import sys

f = os.path.expanduser("~/Downloads/orta_olcekli_firma_butce_sablonu.xlsx")
if not os.path.exists(f):
    print(f"File not found: {f}")
    sys.exit(1)

xls = pd.ExcelFile(f)
print("=" * 60)
print("Sheet Names:", xls.sheet_names)
print("=" * 60)

for sheet in xls.sheet_names:
    df = pd.read_excel(f, sheet_name=sheet, header=None)
    print(f"\n{'=' * 60}")
    print(f"Sheet: {sheet} | Full Shape: {df.shape}")
    print(f"{'=' * 60}")
    # Show first 20 rows
    print(df.head(20).to_string())
    print()
