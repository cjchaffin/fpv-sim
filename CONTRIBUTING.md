# Contributing to Kiln FPV

The private repository is [cjchaffin/fpv-sim](https://github.com/cjchaffin/fpv-sim). The integration branch is `main`. The source can be ahead of the current playable. Check [the build ledger](outputs/Build-Status.md) before assuming a feature shipped. A GitHub sign-in with repository access is required. No one is invited automatically.

## Independent agents

Follow [team reporting](docs/Team-Reporting.md) when accepting a task and throughout the assignment. Send project-only summaries from your own checkout to the private dashboard branch. Keep your code on your topic branch.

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
