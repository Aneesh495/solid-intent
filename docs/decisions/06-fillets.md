# Use concentric corner contours

A square container with a rounded exterior needs a matching pocket to preserve wall thickness.

Sample both quarter circles with twelve chords. Use constrained triangulation on caps and stitch corresponding contour edges. Measure the actual polygon separation.

A stair-step corner could use the rectilinear grid. The chord model requires a separate surface path and excludes radii with insufficient inner wall. Compare against independent buffered polygons.

[Implementation](../../solid/fillet.py) · [Editable diagram](../diagrams/06-fillets.dot)

![Use concentric corner contours](../diagrams/06-fillets.svg)
