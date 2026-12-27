# Distinguish local support from bed reachability

Material can have an unsupported underside that is inaccessible from the bed because a lower shelf blocks it.

Project exposed undersides along the build axis. Record blocked columns and sample positive Z layers at the profile pitch. Reject layers with no previous contact.

A single overhang angle cannot distinguish those cases. The model omits actual toolpaths and support planning. Inspect the bracket slot and clip lips in the slicer.

[Implementation](../../solid/sections.py) · [Editable diagram](../diagrams/08-printing.dot)

![Distinguish local support from bed reachability](../diagrams/08-printing.svg)
