# Automatic agent reporting

Every Kiln assignment starts with reporting. The coordinator supplies a unique role, exact task title and exclusive paths. Agents start the monitor themselves before editing, without waiting for a reminder. Keep it running alongside the assignment as a long-running tool call. Use the current checkout root. The examples below are illustrative.

## Independent checkout on any computer

Use Python 3.10+, Git and the GitHub CLI signed into the private cjchaffin/fpv-sim repository with write access. Start from the updated main on your own topic branch. No background service, startup entry or Git hook is needed.

```powershell
python -B outputs/team.py Radio "Hold to calibrate" Active "Checking the center hold after reconnect" --scope src/radio --scope tests/radio
```

The first update appears immediately. Active continues running and checks the assigned files every ten seconds. It reports changed file counts and broad project areas on the first change and at most once a minute thereafter. Run the tool asynchronously so the agent can continue working. Scope is optional for single-task independent checkouts. Without it the monitor covers game, src, firmware, docs, tests and tools. Scope is required for shared local work.

## Agents sharing the lead checkout

Add `--local` and one or more `--scope` arguments for the exact assigned files or directories. This writes only local reports. The lead never publishes local activity files or the ideas inbox.

```powershell
python -B outputs/team.py World "Dispatch hall" Active "Checking the sorting tower" --local --scope tools/site/dispatch.py
```

## Milestones and handoff

Use the same role, title, checkout and branch for the entire assignment. Independently report blockers, test results with evidence, and handoff. Keep `--local` on shared lead reports. Run these commands alongside the monitor, then end the old tool call. Active restarts monitoring. Use `--once` for a single Active note without monitoring.

```powershell
python -B outputs/team.py Radio "Hold to calibrate" Tested "Synthetic hold checks passed. Physical travel remains unverified."
```

States are Active, Blocked, Tested, Next, Paused and Handoff. A newer report for the same assignment supersedes the old monitor before its next update. The monitor stops on branch change, after 30 minutes without edits or when interrupted. Restart it when resuming. If the CLI cannot authenticate, notify the lead and use the existing project handoff. Never send private details to obtain access.

## Dashboard

The lead runs outputs/Open Dashboard.cmd. Agents shows each role and its current task. Select a row for details or expand all tasks. The local feed polls every second. Private GitHub updates are checked about every 15 seconds. Quiet means ten minutes since the latest Active report. Automatic edits never establish tests, delivery or presence. The coordinator reconciles evidence at release.

Older checkouts still appear through GitHub branch commits and open pull requests, even without a reporter. The dashboard reads up to 100 branch tips and 50 open pull requests. It labels unassigned branches by branch name. A GitHub outage retains the last results in memory while retrying. Unpushed remote work requires the monitor running on that machine.

## Privacy and distribution

Independent reports go to the private dashboard-live branch only. Do not merge that branch. GitHub retains report history. The reporter shares role, task, branch, state, summary and UTC timestamp. Monitored file paths, contents, logs and pilot data stay local. Keep all names and summaries project-only. Never put personal information or secrets in them.

Use the reviewed reporter in the project checkout. For older checkouts the coordinator can provide the [private reporter](https://github.com/cjchaffin/fpv-sim/blob/dashboard-live/outputs/team.py) and [this guide](https://github.com/cjchaffin/fpv-sim/blob/dashboard-live/docs/Team-Reporting.md). Inspect the helper in approved scratch and invoke its absolute path from the topic checkout. No automatic download or remote code execution is needed.
