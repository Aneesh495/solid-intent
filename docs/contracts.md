# Contracts

## Program v1

A design carries `version` (integer 1), `family`, `profile`, `values_um`, `input_units` and `locked`. Keys are case-sensitive in the saved document. The text importer lowercases ASCII names. Values are integer micrometres, with one original unit per value. Locks are a sorted list of unique keys. An interview can save a partial document. Compilation requires all mandatory keys. Changing an existing lock requires explicit unlocking in the editor.

| Family | Required beyond width, depth, height, wall | Optional |
| --- | --- | --- |
| clip | diameter, clearance | offset, lip |
| rack | diameter, clearance, pitch | none |
| enclosure | key, clearance | offset |
| box | none | radius |
| organizer | divider | none |
| bracket | fastener, clearance | none |
| knob | shaft, clearance | none |
| adapter | shaft, port, clearance | none |

The origin is the lower left of the bed. Width, depth and height follow X, Y and Z. Clearance is per side. A divider starts at the specified X coordinate. A shifted feature moves toward positive X. A square socket accepts a square shaft measured across flats. The bracket has square through slots. A cable clip is an open saddle unless a retaining lip is specified. The enclosure height is the tray height. The lid prints beside it. The assembled height adds one wall thickness.

## Manufacturing assumptions

| Profile | Nozzle mm | Layer mm | Surface error mm | Bed mm | Bridge mm |
| --- | ---: | ---: | ---: | --- | ---: |
| pla | 0.4 | 0.2 | 0.10 | 200 × 200 × 180 | 8 |
| petg | 0.6 | 0.3 | 0.18 | 180 × 180 × 160 | 6 |
| fine | 0.25 | 0.1 | 0.06 | 120 × 120 × 120 | 4 |

These are local design assumptions. The structural wall must cover two bead widths and three layers. The notch retains at least half the specified wall. Occupied axial runs need at least one bead. Shape checks include exact integer bounds and volume, opposite directed edges, connected vertex links and one shell per part. The rounded box uses 12 chords per corner and checks the tessellated wall. A sub-micrometre vertex snap differs from the chord approximation of a true circle.

The report records build direction, bed extent, the feature graph, parameter bounds with other values held fixed, reference names and per-part checks. A support region is an underside rectangle with no immediate material below. A blocked region has material farther down the same column. Layer samples use centers, clamped to the model at the final layer. The three orientations are per-part alternatives. Rounded box side orientations are unassessed. Printer substitutions rerun the rules under each profile.

## Evidence and failure handling

The ZIP stores uncompressed files. A manifest maps each member to SHA-256. Verify checks byte identity after regeneration and imports fresh 3MF and STL through independent readers. The oracle compares every open Z slab against its own family formulas. Use `--expected` with a trusted parameter document to bind the intended dimensions. An attacker who replaces an entire valid design can generate a new internally consistent bundle.

A CLI error returns exit 2 and JSON with code, message and affected fields. Duplicate publication fails before replacing an existing file. Files publish individually through a staged hard link. On a crash a hidden temporary directory may remain. Recover by using a fresh path and rechecking the manifest. For a two-output command the parameter file can survive an export failure.

The local server accepts JSON under 16 KiB. Requests allow 1024 ASCII characters. The browser stores the last 30 parameter states per origin. A failed design disables mesh export. A rejected syntax edit preserves the last accepted design. Use a saved parameter JSON to resume on another port.

The verifier caps design archives at 2 MB and campaign input at 4 MB. Profiles cap work by dimensions, fixed feature counts and layer budgets. Browser drawing input is limited to PNG or JPEG under 5 MB and 12 megapixels. Use an orthographic drawing or a planar photo with scale in the same plane. Calibration inherits perspective and click errors. No image leaves the browser.
