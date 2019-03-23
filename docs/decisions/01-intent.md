# Keep units at the input boundary

A cable described as a quarter inch must retain its origin even when the next edit uses millimetres.

Convert with decimal arithmetic once. Store exact integer micrometres and a unit per field. Refuse a fractional micrometre or a mixed-unit utterance.

A binary float pipeline introduces rounding near a lock or equality check. Exact conversion declines some inch fractions. Test a 0.5 inch revision and a 0.0001 inch rejection.

[Implementation](../../solid/intent.py) · [Editable diagram](../diagrams/01-intent.dot)

![Keep units at the input boundary](../diagrams/01-intent.svg)
