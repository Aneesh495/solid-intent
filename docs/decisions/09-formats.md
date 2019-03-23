# Use explicit millimetres and read the exported bytes

The assembly contains two separated parts. Importers can interpret units or build items differently.

Write separate 3MF objects and one STL triangle stream. Read the former through lib3mf and split the latter in Trimesh. Check bounds, shell count, orientation and separation.

An in-memory mesh check would miss serialization faults. STL leaves the unit implicit. Verify the header convention and compare dimensions after import.

[Implementation](../../solid/readback.py) · [Editable diagram](../diagrams/09-formats.dot)

![Use explicit millimetres and read the exported bytes](../diagrams/09-formats.svg)
