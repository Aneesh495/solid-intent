# From a cable measurement to a revised section

Start from a 6 mm cable. Ask for a 24 mm base, 12 mm depth, 8 mm height and 2 mm wall. The base is the reference dimension.

```sh
solid compile "clip lock width 24mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm" --program-out first.json -o first.zip
solid revise first.json "Change clearance to .5mm per side" -o second.zip
solid compare first.zip second.zip --station 6
```

[The parser](../../solid/intent.py) stores clearance as 300 µm and locks width. [The seat builder](../../solid/geometry.py) subtracts a 6600 µm channel centered at X = 12000 µm. Its floor is at Z = 2000 µm. The two side walls end at Z = 8000 µm.

The second command moves each channel face by 200 µm. [The section oracle](../../solid/oracle.py) reconstructs two contours at Y = 6 mm. The section drops from 152.4 to 150.0 mm². The difference is 0.4 mm times the 6 mm open height. A width edit returns `locked`. An offset that consumes the right wall returns `datum`.

[The slicer preview](../../scripts/preview.py) recovers the same dimensions from separate external perimeter paths at Z = 4 mm. It subtracts 0.45 mm from the inside centerline gap and adds 0.45 mm to the outside span. This is a digital gauge. A physical test requires a printed part and the actual cable.
