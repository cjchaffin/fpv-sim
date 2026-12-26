# Contributing to Kiln FPV

1. [Search existing ideas](https://github.com/cjchaffin/fpv-sim/issues). Add your example there or open an issue. For major changes, wait for the owner to agree on scope.
2. Fork this repository on GitHub. Clone your fork and create a branch from current main. Keep one change per branch.
3. AI help is welcome. Review every change yourself, check asset permissions and test with synthetic data in an isolated local work folder. Keep credentials, pilot profiles, logs, binaries and generated files out of commits.
4. Open a pull request from your fork into cjchaffin/fpv-sim main. Link the issue, explain what changes for the pilot, list checks and flag anything untested. The owner reviews and decides what gets merged.

## Example prompt for your AI

> Read AGENTS.md and CONTRIBUTING.md in my fork. Inspect issue #123 as a feature request. Explain a small implementation plan, make the change on a new branch, add a regression test and show me the diff and test results. Wait for my review before pushing or opening a pull request.

Replace #123 with your issue number. The [first scenery exercise](docs/Getting-Started.md#first-experiment) runs with Python alone. For an isolated radio regression on Windows with Visual Studio 2022 C++ build tools, run `./tests/radio/Run.ps1 -WorkDir $work` in PowerShell using the absolute local scratch path from [Building](docs/Building.md#build-and-check).

## Assigned team members only

The public repository is [cjchaffin/fpv-sim](https://github.com/cjchaffin/fpv-sim). The integration branch is `main`. The source can be ahead of the current playable. Check [the build ledger](outputs/Build-Status.md) before assuming a feature shipped. Direct pushes require explicit write access. No one is invited automatically.

### Independent agents

Follow [team reporting](docs/Team-Reporting.md) when accepting a task and throughout the assignment. Send project-only summaries from your own checkout to the public dashboard branch. Keep your code on your topic branch.

1. Read [AGENTS.md](AGENTS.md), the latest ledger, then the design or test notes relevant to your change. On CJ’s PC follow the existing Obsidian continuity instructions first. Private local notes are optional outside that PC.
2. Start from the current `origin/main` in your own checkout. Put a temporary checkout under the current thread’s local work directory. Keep each agent’s caches, builds, logs, test data and editor state there. Leave the lead’s open working tree and its branch alone.
3. Tell the lead your proposed scope and files. Split ownership by directory or module. Branch names such as `agent/radio-switch` and `agent/east-roof` help everyone find related work.
4. Commit only the reviewed source files for your change. Run relevant tests and document the environment. Push your topic branch and propose a pull request into `main` when authorized. Summarize changed behavior, proof, risks and any unavailable hardware checks. Leave merging, release builds and GPU scheduling to the lead.

An independent agent starting from a clean Windows shell with an absolute local scratch path in `$work` can use the following commands. The topic and new checkout directory must be unique.

```powershell
git clone https://github.com/cjchaffin/fpv-sim.git "$work\topic-checkout"
Set-Location -LiteralPath "$work\topic-checkout"
git switch -c agent/topic origin/main
git status --short --branch
```

After editing and testing, inspect the exact diff and use named paths for staging.

```powershell
git diff --check
git add -- path/to/changed-file
git diff --cached
git commit -m "Explain the pilot-visible change"
git push --set-upstream origin HEAD
```

Agents explicitly sharing the lead's checkout work on disjoint paths only and hand off their edits without staging, switching branches or pushing. The lead reviews the combined diff, fetches the latest branch state, tests the integrated result and pushes verified checkpoints. Synchronization happens at checkpoints. Avoid force-pushes or rewriting another agent's history.

## Boundaries

- Keep real configurations, logs, personal data, historical chats, private reference projects, credentials and generated dependencies out of the repository. Use synthetic traces for regressions.
- The adapter, native extension and packaged game belong to a matched build. Never replace just one DLL in a working package.
- Source artwork needs its origin, license and hash. Document generated assets and their seeds. Avoid binary changes to shared assets in multiple branches.
- New playable versions stay under local `outputs/Play`. Retain the last working folder. Do not publish releases, expose the controller to a LAN, operate on physical flight controllers or grant account access.
