# Register a keyed lid

```sh
solid compile "enclosure width 40mm depth 30mm height 20mm wall 2mm key 6mm clearance .2mm offset 3mm" -o case.zip
solid verify case.zip
unzip -p case.zip report.json
```

[Tray and cover features](../../solid/geometry.py) use bed coordinates. The tray occupies X = 0 to 40 mm. The cover starts at X = 45 mm and carries a 35.6 × 25.6 mm plug. The key starts at X = 65 mm on the printed cover.

[The mating check](../../solid/features.py) maps a lid point to (x − 45, 30 − y, 22 − z). The key now spans X = 20 to 26 mm and Y = 27.8 to 28.8 mm. Its top lands at the 20 mm seating plane. The tray notch ends at Y = 29 mm and contains the tab with a 0.2 mm side allowance.

[The profile](../../solid/profile.py) assumes 0.1 mm error on each printed surface. The predicted clearance range includes zero. A switch to PETG fails the two-bead rule at the 1 mm residual notch wall. Increase the wall and recheck the resulting smaller pocket.
