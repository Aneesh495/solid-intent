# Test a handoff against the original

```sh
solid compile "box width 40mm depth 30mm height 16mm wall 2mm radius 4mm" --program-out box.json -o box.zip
solid verify box.zip --expected box.json
```

[The exporter](../../solid/bundle.py) computes the geometry, checks each mesh reader and writes a deterministic archive. [The rounded bin](../../solid/fillet.py) uses two loops and a triangulated top ring. The inner radius is 2 mm. The report records the closest actual polygon separation.

Edit the JSON reference to a 5 mm radius and repeat the verification. The reference check fails before replay. Editing the archived program and recalculating the manifest also fails, this time because the regenerated boundary differs.

[The campaign](../../solid/campaign.py) runs eight semantic controls after recomputing ordinary hashes. The independent checker derives slab contours from imported coordinates. It tests the actual opening, even when the exterior dimensions and volume look plausible.
