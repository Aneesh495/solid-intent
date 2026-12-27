# Solid Intent

Solid Intent turns a measured part into an editable design, checks the fit and exports a 3MF or STL. The browser and CLI use the same local compiler. The editor runs on loopback and stores design history in your browser.

![The revised cable saddle with a locked 24 mm base and a 7 mm opening](docs/editor.png)

## Run the editor

Use Python 3.13.11 and uv. From the checkout run

```sh
make bootstrap
make demo
```

Open [127.0.0.1:8765](http://127.0.0.1:8765). Select a template, edit the request and apply it. You can also start with `clip` and fill the missing measurements. The editor marks conflicting fields and offers single-field repairs when it finds one. Use the lock beside a dimension to protect it across edits.

Drag to rotate, scroll to zoom and select a feature to focus the view. Front, top and side show moving sections. Support marks exposed undersides and blocked bed columns. The drawing tool lets you calibrate a side-on image using a known length, then mark the distance to use. The browser keeps the image local.

## Try a revision

Use a fresh directory for outputs. The example fits a 6 mm cable and reserves 0.3 mm on each side.

```sh
uv run solid compile "clip lock width 24mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm" --program-out clip.json -o clip.zip
uv run solid revise clip.json "change clearance to .5mm" -o changed.zip
uv run solid verify changed.zip
uv run solid compare clip.zip changed.zip --station 6
```

The opening grows from 6.6 to 7.0 mm. At Y = 6 mm the solid section loses 2.4 mm². The locked width stays at 24 mm. Use `solid verify clip.zip --expected clip.json` to check a handoff against the original. A standalone STL or 3MF requires the expected JSON.

## Design vocabulary

Use `solid templates` for the eight editable examples. Each measurement requires a unit. Use mm, cm or in consistently within a request. Separate revisions may use different units. A profile can be set using `--profile pla`, `--profile fine` or `--profile petg`.

| Family | Geometry |
| --- | --- |
| Clip | Single open channel with optional retention lips |
| Cable organizer | Two to six seats with a specified pitch |
| Enclosure | Two-piece case with an offset registration tab |
| Box | Open bin with optional concentric corner fillets |
| Organizer | Two compartments separated by a movable divider |
| Bracket | Light-duty right angle with square fastener slots |
| Adapter | Two square ports with a stepped transition |
| Knob | Blind square socket |

The parser accepts named measurements and limited conversational forms. The learned family suggestion requires confirmation. The solver uses integer micrometres, evaluates fitted dimensions and derives conditional edit bounds. The feature compiler partitions space at cut planes, checks the boundary and compares its signed volume with occupied cells. A separate polygon path handles rounded bins.

## Verification

```sh
make test
make acceptance
make verify
```

Set `SOLID_BROWSER` to a Chromium executable to include browser automation. Acceptance writes to a new path under `runs`. Replay checks source and input hashes, re-evaluates the complete corpus and rejects semantic changes after rehashing. The preview release includes a wheel, validated examples, campaign data, printer guide and independent slicer observations.

The frozen synthetic workload covers 168 successful designs, 28 incomplete requests and 42 rejections. Both formats are inspected by independent readers and checked at each open Z slab. Eight rehashed changes fail verification. The family proposer gets 22 of 28 held-out phrases right, abstains on five and misclassifies one.

The profiles are assumptions about extrusion and dimensional error. Actual shrinkage, snap fatigue, load capacity and physical fit require measurements. The twelve-variant bench campaign remains open. Use the designs for benign household applications.

## Guides

- [Data contracts and profile assumptions](docs/contracts.md)
- [Design decisions and diagrams](docs/decisions/README.md)
- [Clip revision](docs/walkthroughs/clip.md) · [Keyed lid](docs/walkthroughs/enclosure.md) · [Repair](docs/walkthroughs/repair.md) · [Verification](docs/walkthroughs/verification.md)
- [Bench and slicer guide](docs/bench.md) · [Performance method](docs/performance.md) · [Release verification](docs/release.md)
- [Sources and scope](docs/references.md) · [MIT license](LICENSE)
