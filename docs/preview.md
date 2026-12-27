# Solid Intent preview 1

This preview includes a local 3D editor, command-line tools, eight design families, editable parameter documents and two mesh formats. It runs with Python 3.13.11 on macOS arm64 or Linux x86-64.

Install with `uv venv --python 3.13.11` and `uv pip install solid_intent-0.1.0rc1-py3-none-any.whl`. Run `.venv/bin/solid serve` and open the loopback URL. Use `.venv/bin/solid verify design.zip` on a downloaded design bundle.

The campaign covers 168 compiled and regenerated designs, 28 incomplete requests and 42 rejections. Eight rehashed semantic changes are rejected. The synthetic family proposer correctly suggests 22 of 28 held-out names, abstains five times and misclassifies one. Suggestions require user confirmation.

The release includes 20 model bundles, a bench plan, an editor capture, source hashes, campaign evidence, raw timing observations and 40 independent PrusaSlicer previews. Use `shasum -a 256 -c SHA256SUMS` to check the downloaded assets.

Physical printing and fit measurements remain open. The project also falls short of the brief's implementation size and history targets. The profiles estimate clearance and support needs. They carry no strength rating. The editor covers a finite measurement grammar and calibrated image annotations.
