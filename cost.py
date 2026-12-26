"""Example: python cost.py 360 45 (actual spend in INR and verified rescues)."""
from decimal import Decimal
import sys

if len(sys.argv) != 3:
    raise SystemExit('Enter total spend in INR and the number of verified rescues.')
total, rescues = Decimal(sys.argv[1]), int(sys.argv[2])
if total < 0 or rescues < 0:
    raise SystemExit('Amounts cannot be negative.')
print(f'INR {total / rescues:.2f} per verified rescue' if rescues else 'No verified rescues yet.')
