# Make an infeasible request editable

```sh
solid compile "clip lock width 10mm depth 12mm height 8mm lock wall 2mm diameter 6mm clearance 1mm" --program-out draft.json
solid revise draft.json "set clearance to 0mm" -o contact.zip
```

The first command exits 2 and preserves the partial design when asked for a parameter output. Its 8 mm opening and two 2 mm walls need 12 mm of width. [The conflicting fields](../../solid/geometry.py) are width, diameter, clearance and wall.

[The proposal search](../../solid/repair.py) keeps the 6 mm measurement and the locked dimensions. It tests zero clearance as an explicit alternative. The change is feasible on paper, but [the tolerance report](../../solid/profile.py) warns that interference is possible. The browser presents this as a separate choice.

With width unlocked, a second feasible option is to increase the base to 12 mm. With all relevant dimensions locked, the repair search can return an empty list. The search only tests single edits.
