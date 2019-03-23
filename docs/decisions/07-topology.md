# Check vertex links as well as edge incidence

Two solids can touch at one vertex while every edge appears twice.

Require opposite edge traversals, cyclic links, one connected shell and positive signed volume. For grid parts compare the integral against occupied cells.

Edge counts alone accept a pinched vertex. These checks assume generated surfaces. General self-intersection detection would be needed for arbitrary mesh imports.

[Implementation](../../solid/mesh.py) · [Editable diagram](../diagrams/07-topology.dot)

![Check vertex links as well as edge incidence](../diagrams/07-topology.svg)
