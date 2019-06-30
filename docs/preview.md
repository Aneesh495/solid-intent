# Solid Intent preview 2

This preview includes a local 3D editor, command-line tools, eight design families, editable parameter documents and two mesh formats. It runs with Python 3.13.11 on macOS arm64 or Linux x86-64.

Install with `uv venv --python 3.13.11` and `uv pip install solid_intent-0.1.0rc2-py3-none-any.whl`. Run `.venv/bin/solid serve` and open the loopback URL. Use `.venv/bin/solid verify design.zip` on a downloaded design bundle.

The campaign covers 168 compiled and regenerated designs, 28 incomplete requests and 42 rejections. Eight rehashed semantic changes are rejected. The synthetic family proposer correctly suggests 22 of 28 held-out names, abstains five times and misclassifies one. Suggestions require user confirmation.

The release includes 21 model bundles, a blank worksheet for 72 readings, a bench plan, an editor capture, source hashes, campaign evidence, raw timing observations and 42 independent PrusaSlicer previews. Both formats were checked for all twelve planned physical variants. The slicer gauges measure cable channel width, enclosure pocket and plug widths and knob socket dimensions.

The second synthetic cable measurement changes diameter from 6 to 6.2 mm and per-side clearance from 0.3 to 0.45 mm. The 24 mm base stays locked. The opening reaches 7.1 mm and the section at Y = 6 mm loses 3.0 mm².

Use `shasum -a 256 -c SHA256SUMS` to check downloaded files. GitHub Actions attests the ten Linux build assets. The operator supplies the macOS slicer capture and combined checksum manifest separately.

Physical printing and fit measurements remain open. The project also falls short of the brief's implementation size target. The profiles estimate clearance and support needs. They carry no strength rating. The editor covers a finite measurement grammar and calibrated image annotations.
