import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engineering_parser import EngineeringParser

test_samples = [
    'D26.950.03',
    '4.50.1',
    '11.850.05',
    '6.85',
    'RO.30.1',
    'RO.5',
    '12.5S',
    '20+2',
    '022.8 0.1',
    '020',
    '010.5 0.1',
    '09.72 0.02',
    '03.66',
    'r 00.13 A',
    '0.1 A',
    'SYM'
]

for t in test_samples:
    res = EngineeringParser.parse_characteristic(t)
    print(f"{t:15s} -> Clean: {res['cleaned_text']:20s} | Type: {res['type']:15s} | Nom: {res['nominal']} | Tol: (+{res['upper_tol']}/-{res['lower_tol']})")
