# Kiln agent updates

The coordinator gives each worker a unique role and a stable task title. Report at start, on meaningful progress, when blocked, after testing and before stepping away. Refresh during long tasks at least every ten minutes when practical. State what actually ran and what remains. Keep the role, task and branch stable for that assignment. Send one update per task. A handoff closes the worker’s activity on the old branch.

## Independent checkouts

From a topic branch of the private `cjchaffin/fpv-sim` repository, use Python 3.10+ and the GitHub CLI signed in with repo write access. For example

```powershell
python -B outputs/team.py "Radio" "Hold to calibrate" Active "Checking the center hold after a reconnect"
```

Choose Active, Blocked, Tested, Next, Paused or Handoff. The agent supplies a short single-line project summary. Only the named role, task, state, note, current branch and timestamp are published. Never submit private ideas, machine names, personal paths, logs, credentials or pilot data. The private repository retains history. This command writes a status file to `dashboard-live` through GitHub without switching branches, staging files or pushing your checkout. Do not merge the status branch. Retry a failed write. If you lack access, relay the update to the lead.

If your checkout predates the helper, retrieve the private [reporter](https://github.com/cjchaffin/fpv-sim/blob/dashboard-live/outputs/team.py) to your approved local scratch folder and inspect it. Run it from your topic checkout with that absolute script path. The lead can pass this guide directly from [dashboard-live](https://github.com/cjchaffin/fpv-sim/blob/dashboard-live/docs/Team-Reporting.md).

## Shared lead checkout

Use the local Dashboard.pyw command in AGENTS.md. Local files and inbox entries stay on this PC. The dashboard never publishes them. The lead uses dated checkpoint headings and reconciles agent reports before release.

## Reading the dashboard

Open outputs/Open Dashboard.cmd on the lead PC. Agents groups the latest report for each role, source and task. Select one to read it in full. Local polling runs every second. GitHub polling runs about every 15 seconds while the app is open. Quiet means ten minutes since an Active report. Previous marks older checkpoints or work superseded by a test result. These labels describe reports, not agent presence. Remote updates with matching task names after the dated checkpoint can update both charts. Only the coordinator records delivery. Other assignments remain visible in Agents.

The branch list shows the latest commit on up to 100 branches, excluding the status channel. It cannot observe remote unsaved work. An offline warning means the app is retrying and shows the last successful results in memory. Verify connectivity and GitHub CLI access to the private repo on the lead PC. No inbound listener is required.
