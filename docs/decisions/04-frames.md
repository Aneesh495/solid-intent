# Separate assembly and print coordinates

A keyed lid is printed beside the tray. Intersecting its print coordinates with the pocket says nothing about fit.

Flip the lid by 180 degrees around X and translate it to the seating plane. Check the boss and tab against the pocket and notch. Keep the plate gap in the exported coordinates.

A single world frame would require moving the lid on export. The explicit transform adds a second datum to verify. Test an off-center tab and an impossible shift.

[Implementation](../../solid/features.py) · [Editable diagram](../diagrams/04-frames.dot)

![Separate assembly and print coordinates](../diagrams/04-frames.svg)
