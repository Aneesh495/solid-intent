# Solid Intent

A dimensional compiler for household parts. Start with a measured cable, a per-side allowance and a locked base.

```sh
uv sync --locked
uv run solid "clip lock width 24mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm" -o clip.stl
```

The first slice produces an open cable saddle. The output is in millimetres. An incomplete request returns the missing measurements.
