# Solid Intent

A dimensional compiler for household parts. Start with a measured cable, a per-side allowance and a locked base.

```sh
uv sync --locked
uv run solid compile "clip lock width 24mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm" --program-out clip.json -o clip.zip
uv run solid revise clip.json "change clearance to .5mm" -o changed.zip
uv run solid verify changed.zip
uv run solid compare clip.zip changed.zip --station 6
```

The output is in millimetres. An incomplete request returns the missing measurements.
