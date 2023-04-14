"""Compare GitHub-hosted asset identities with the verified local manifest."""

import argparse
from pathlib import Path
from subprocess import check_output

from solid.bundle import decode, digest, read
from solid.intent import Fault
from release import VERSION, manifest

REPO = "Aneesh495/solid-intent"


def api(endpoint):
    return decode(check_output(["gh", "api", f"repos/{REPO}/{endpoint}"], timeout=30))


def check(directory, revision, draft):
    ref = api("git/ref/tags/" + VERSION)["object"]
    if ref["type"] != "commit" or ref["sha"] != revision:
        raise Fault("release", "The tag does not identify the checked commit.")
    if draft:
        releases = api("releases")
        release = next(item for item in releases if item["tag_name"] == VERSION)
    else:
        release = api("releases/tags/" + VERSION)
    if release["draft"] != draft or not release["prerelease"]:
        raise Fault("release", "Unexpected publication state.")
    if read(directory / "SHA256SUMS") != manifest(directory):
        raise Fault("release", "Local manifest differs.")
    assets = {asset["name"]: asset for asset in release["assets"]}
    if set(assets) != {p.name for p in directory.iterdir()}:
        raise Fault("release", "Hosted assets differ from the verified set.")
    for name, asset in assets.items():
        data = read(directory / name, 12_000_000)
        if (
            asset["state"] != "uploaded"
            or asset["size"] != len(data)
            or asset["digest"] != "sha256:" + digest(data)
        ):
            raise Fault("release", f"Remote digest mismatch for {name}.")
    print(release["html_url"], len(assets), "assets verified", revision)


def verify_provenance(directory, revision):
    # The operator attaches the macOS preview and combined manifest after Linux staging.
    staged = sorted(p for p in directory.iterdir() if p.name not in {"slicer.json", "SHA256SUMS"})
    for path in staged:
        check_output(
            [
                "gh",
                "attestation",
                "verify",
                str(path),
                "--repo",
                REPO,
                "--signer-workflow",
                REPO + "/.github/workflows/release.yml",
                "--source-ref",
                "refs/tags/" + VERSION,
                "--source-digest",
                revision,
                "--deny-self-hosted-runners",
            ],
            timeout=45,
        )
    print(len(staged), "build assets attested on GitHub Actions")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("directory", type=Path)
    cli.add_argument("revision")
    cli.add_argument("--draft", action="store_true")
    args = cli.parse_args()
    check(args.directory, args.revision, args.draft)
    verify_provenance(args.directory, args.revision)
