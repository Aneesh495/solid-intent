# From a measurement to a printer

Use a calibrated FFF printer and benign parts only. The synthetic plan in [bench.json](../solid/data/bench.json) covers four clearances on each of three fit families. The 12 variants have no physical observations. Record failures as well as successful fits.

## Reproduce the model

Install Python 3.13.11 and uv. Run `make bootstrap` from the source tree or install the wheel using the release instructions. For an editable sample run

```sh
solid compile "clip lock width 24mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm" --program-out base.json -o base.zip
solid verify base.zip --expected base.json
solid revise base.json "change clearance to .5mm" -o revised.zip
solid compare base.zip revised.zip --station 6
unzip revised.zip -d revised
```

Use a fresh output path each time. A complete design ZIP contains a versioned program, report, 3MF, STL and member digests. The STL assumes millimetres. The 3MF declares millimetres. Compare the report with the slicer dimensions before accepting import. A clip is 24 × 12 × 8 mm. An enclosure is two parts with a 5 mm separation. Its lid prints face down and flips around X for assembly.

## Digital preview

Use PrusaSlicer 2.9.8. For the preview campaign, mount the verified macOS image from the [official release](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8). Its SHA-256 is `5197755e24f3f11d354b8920b95dbaed20049ad4cea70656d2a7f7e98171a2c3`. Run the script from the source checkout with the CLI executable path.

```sh
.venv/bin/python scripts/preview.py /path/to/PrusaSlicer --revision "$(git rev-parse HEAD)" --out preview.json
```

The script sets a 0.4 mm nozzle, 0.2 mm layer and first layer, 0.45 mm perimeter widths and two threads. It reads all layers and keeps external perimeter coordinates and the raw G-code hash. It deletes temporary toolpaths. The clip gauge uses the inside perimeter centerline distance minus a bead width at Z = 4 mm. The outer span adds one bead width. The knob gauge measures the square socket on both axes at the same layer. The enclosure gauge measures the plug and pocket widths at Z = 3 mm. The clearance is half the difference. These are digital toolpath estimates only.

## Physical campaign

1. Check the actual printer bed, material, extrusion calibration and nozzle. Start from the manufacturer's profile for the exact device. Record machine, firmware, slicer, spool, nozzle, layer, extrusion width, temperature, speed, support and any compensation. Save the profile and part digest with each run.
2. Slice each named model separately from the supplied model archive. Open the 3MF or STL inside each design ZIP. Confirm scale, orientation, layer count, slot continuity, support and bed clearance. Check the first layer and inspect the layer at each feature transition. Use the device's own validated start and end routines.
3. Print all twelve variants. Let them cool. Photograph each side with a scale. Preserve broken prints and record interrupted runs. Identify each print by variant, replicate and date. Record delamination, missing walls, distortion, blocked openings and visible seam defects.
4. Zero the caliper against a known standard and log its resolution. Measure each base and mating width at three stations, twice per station. Record the actual mate diameter or across-flats dimension independently. For the enclosure measure both the inside pocket and outside plug, then inspect tab engagement and seating. For the clip check entry and seating without forcing it. For the knob test a loose square gauge.
5. For each reading calculate per-side clearance as (opening minus mate) / 2. For an enclosure use (pocket minus plug) / 2. Report signed error against the program, mean and sample variance with denominator n minus one. Keep repeat readings separate from independent print replicates. Record fit as free, snug, interference, failed or untested. Document the reason for missing values.

Use the blank `readings.csv` supplied in the release or generate a new worksheet using `solid bench-sheet -o readings.csv`. It contains 72 empty rows for the twelve variants. Record raw observations as CSV with columns

```text
id,replicate,station,repeat,base_mm,opening_mm,mate_mm,wall_mm,fit,delamination,wall_failure,notes
```

Use the variant ID from the plan, a unique print ID for replicate, stations 1 to 3 and repeats 1 to 2. Use yes, no or unknown for the two defect columns. For a missing reading, leave all four dimensions blank, mark failed or untested and include a note.

```sh
solid bench readings.csv -o measurements.json
```

Each report keeps the raw CSV and plan digests, nominal widths, signed errors, missed stations and per-print variance. The importer computes between-print variance from complete replicate means. One finished print yields a null between-print variance. Blank rows are ignored. The importer labels results as operator supplied. Keep the original readings with the machine profile and photos. A complete CSV alone cannot establish physical provenance.

The profile error is a design assumption. A measured interval needs actual prints. No strength rating, fatigue test or safety-critical service is covered.
