# Read the wordless instrument

No visible prose is necessary to explore the two modes. Accessible control names and tooltips remain available. All examples and outputs are calculated from the selected CSV, with no connection to any robot. Labels Ⅰ and Ⅱ correspond to the first and second release in the file.

## 1. Queue

Select the top icon with three lines and an arrow. At one person, the two main numbers are **12 min and 36 min** for the included demonstration. The first platform has 12 one-minute calls 5 minutes apart. The second receives 8 one-minute calls at once. One helper cannot begin all 8 immediately. The amber bar is total waiting, mint-gray is service. The larger number is union stopped robot-minutes.
- Robot lights: subdued future, blue active task, amber waiting, mint receiving help, darker mint success, coral failure.
- Under each fleet: hourglass = waiting now; wrench = receiving help now; check = completed successfully so far. The total in top corner counts tasks, not unique physical robots.
- Play, pause, replay, and timeline slider control accelerated playback. The slider is simulation time, not wall time. At the first instant the burst view has 7 waiting and 1 serving.
- The bottom human silhouettes and slider set the same number of hypothetical helpers for each release (each simulated independently). Move from 1 to 8: the burst delay is eliminated; steady stopped time stays at 12 min. More operators never change the supplied success/failure labels.
- A warning triangle indicates overlapping task downtime on the same robot; the large number deduplicates intervals, while the bar sums task-level waiting and service.

## 2. Release comparison

Select the top scatter icon. The two colors represent different releases, not success or failure. The horizontal axis is human seconds per labeled success; vertical is wait-inclusive all-task p95 in seconds. Lower-left is preferable for those two metrics only. The cards show observed completion percentage, success/failure counts, p95 and human seconds per success. If successful completion count is zero, effort per success is unavailable (dash), and that point isn't plotted. Overlaid positions represent a tie. This is not a causal comparison: compare equivalent workloads and consider completion/exposure alongside effort and delay.

## Files

The coin icon opens the separate economics tool. The folder icon chooses a local CSV; the document icon downloads synthetic input; the down-arrow exports computed rows; the circular arrow in the top bar reloads the synthetic example. File/lock icons indicate selected source/local processing. A flask signals the built-in synthetic input. A warning icon means import validation failed and the previous valid data is retained. Use assistive labels/tooltip for exact error details.

All graphics represent task episodes and calculated queue values only. No robot pose, motion, live incident feed, video, external telemetry or training runs are simulated.
