# TakeCheck · Shift handoff

Two reviewers made seven decisions on six robot demonstration clips. **One clip still has no decision.** They agreed on one clip, disagreed on another and left one for a second look. Which four clips should the next shift open?

Run this from the pilot directory with Python 3.10+ (no dependencies):

```sh
python3 handoff.py ../core/sample.json review-a.json review-b.json -o packet.json
python3 -B -m unittest -v
```

The synthetic example intentionally exits **1**. Compare [example.json](example.json): episode 3, frames 106–136, has both “inspect” and “keep.” No vote wins by arriving last.

## On your own recordings

1. Generate a queue with the [core CLI](../core/API.md). Freeze that file and dataset revision. Have teammates open the same JSON in TakeCheck, check clips against the original recording and export their decisions.
2. Substitute that queue and one or more browser exports in the command above. Use a fresh output path outside the dataset. Keep the file order: file 1 is the first export, row 1 its first decision.
3. Resolve file issues and stale votes first. Reopen missing, conflicting, repeated, inspect and review windows in the recording viewer. Repeated choices may represent independent agreement or a duplicate export. A lead reviewer should record the final decisions separately and keep the originals.

Exit 0 means every window has one keep and no discrepancies, pending human sign-off. Exit 1 means reconcile. Exit 2 means an input or output error. The tool never modifies recordings or replaces existing files. Keep packets local: they omit raw traces and source names but include episode IDs.

**Limit:** browser v1 exports have no queue digest or reviewer identity. We check source, synthetic marker, episode, exact frame bounds, center and outstanding count. A changed recording with the same identifiers can slip through. Packet hashes identify the files inspected, not their origin. No safety or training-quality verdict.

**Pilot offer to test: $250 once for one dataset.** The fee would cover assisted setup, a discrepancy walkthrough and a handoff for the next reviewer, not the script. No billing or upload. Measure time to reconcile versus a manual merge and check that every seeded disagreement and omission is accounted for before claiming savings.
