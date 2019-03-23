# Partition at feature boundaries

A uniformly sampled volume can miss a narrow wall or leave a staircase in a small opening.

Collect distinct cut planes from every feature. Apply additions and subtractions to the resulting cells. Emit a face only where the adjacent cell is empty.

A voxel grid trades resolution for memory. Coordinate compression is exact for rectangular features but scales with the product of cut counts. The bounded families keep that product small.

[Implementation](../../solid/geometry.py) · [Editable diagram](../diagrams/05-cells.dot)

![Partition at feature boundaries](../diagrams/05-cells.svg)
