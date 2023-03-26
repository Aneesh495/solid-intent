# Preview publication and verification

The preview tag is `v0.1.0-preview.1`. Check the remote head and Linux CI first. The tag workflow builds the wheel, captures campaign results, installs the wheel into an isolated environment, tests Chromium and stages a draft. The release operator adds the independent macOS preview. See [bench.md](bench.md) for the slicer binary and arguments.

Run from an exact source checkout with the pinned uv environment. Use a new directory for the draft assets. The operator needs GitHub write access for publication.

```sh
revision=$(git rev-parse HEAD)
tag=v0.1.0-preview.1
gh release download "$tag" --dir stage
.venv/bin/python scripts/preview.py /path/to/PrusaSlicer --revision "$revision" --out stage/slicer.json
.venv/bin/python scripts/release.py stage "$revision" --action manifest
.venv/bin/python scripts/release.py stage "$revision" --action verify
gh release upload "$tag" stage/slicer.json stage/SHA256SUMS
.venv/bin/python scripts/hosted.py stage "$revision" --draft
gh release edit "$tag" --draft=false --prerelease
```

Verify the published release from a fresh checkout of the tag and an empty download directory.

```sh
gh release download v0.1.0-preview.1 --dir downloaded
.venv/bin/python scripts/hosted.py downloaded "$(git rev-parse HEAD)"
.venv/bin/python scripts/release.py downloaded "$(git rev-parse HEAD)" --action verify
.venv/bin/python scripts/release.py downloaded "$(git rev-parse HEAD)" --action smoke
```

The release checker binds the tag, Git tree, installed resources, lockfile, design ZIPs, captured outcomes, slicer evidence and workload sample count. The smoke step installs the wheel from outside the checkout. A hash check establishes byte identity. The campaign checker recomputes geometry and outcomes. Preview replay checks stored perimeter coordinates and slicer observations. Re-executing the slicer requires the separately pinned executable.

When an operator check fails, retain the draft and the failed output. A source fix needs a new version and a new campaign. Preserve published tags. Physical measurement evidence is pending. The stable milestone also requires the implementation target and complete acceptance.
