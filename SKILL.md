---
name: matlab-automation
description: MATLAB automation workflow for Codex. Use when working on MATLAB or Octave-style .m projects that need environment detection, saved MATLAB executable paths, batch execution, checkcode/static checks, run/debug/fix loops, MATLAB log analysis, or cross-session project report memory.
---

# MATLAB Automation

## Core Workflow

Use this skill for MATLAB `.m` projects when the user asks Codex to write, run, debug, validate, or repair MATLAB code.

1. At the start of work, check the current project for `.codex-matlab/report.md`.
   - If it exists, read it first and use it to recover prior work state.
   - If it does not exist, continue without creating it until useful work has been completed.
2. Resolve MATLAB through `scripts/matlab_env.py`.
   - On first use, detect and validate MATLAB, then save the baseline path in `state/env.json`.
   - On later uses, use the saved path directly.
   - Do not proactively check the saved executable before every run; only re-detect after a run fails with an environment-like failure.
3. Read relevant `.m` files before editing. Keep changes small and project-local.
4. Run MATLAB through `scripts/matlab_runner.py` after each meaningful change.
5. Diagnose the log, repair, and retry. Limit automatic code-fix loops to 3 attempts unless the user explicitly asks for more.
6. After the user's instruction is genuinely complete, update `.codex-matlab/report.md` with what was done, commands run, MATLAB path, results, and remaining issues.

## Environment Management

Use `scripts/matlab_env.py` for MATLAB discovery and persisted configuration.

Typical commands:

```powershell
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_env.py" detect
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_env.py" get
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_env.py" redetect
```

Discovery order:

1. `MATLAB_EXE` environment variable.
2. Previously saved `state/env.json` path.
3. Known Windows install locations, including `D:/MATLAB/*/bin/matlab.exe` and `C:/Program Files/MATLAB/*/bin/matlab.exe`.

The skill does not download, install, activate, or license MATLAB. If no MATLAB executable is found, explain that the user should install MATLAB and rerun the environment detection.

## Running MATLAB

Use `scripts/matlab_runner.py` to run checks and project entrypoints.

Example for this workspace:

```powershell
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_runner.py" --project-root "D:/signal-system-work/project" --entry "src/main.m"
```

Runner behavior:

- Uses the saved MATLAB path directly when available.
- If no path exists, performs first-time detection.
- Runs MATLAB with `-batch`.
- Adds the project tree to the MATLAB path with `addpath(genpath(projectRoot))`.
- Wraps execution in `try/catch` and prints `getReport(ME, 'extended')` on failure.
- Writes logs under `.codex-matlab/logs/` by default.
- If MATLAB cannot start or the log suggests an environment failure, re-detects MATLAB once and retries the same run once with the new path.

## Debugging Rules

Prefer factual diagnosis from logs over guessing. Read `references/matlab-debugging.md` when handling MATLAB failures.

Fix order:

1. Syntax and parse errors.
2. Missing function or path errors.
3. File path and working-directory errors.
4. Matrix dimension and indexing errors.
5. Toolbox, license, graphics, or GUI/headless issues.

For MATLAB projects, treat compile as `checkcode` plus batch execution unless the project explicitly uses MATLAB Compiler or `mcc`.

## Report Memory

Use `scripts/matlab_memory.py` to read or update the project report.

```powershell
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_memory.py" read --project-root "D:/signal-system-work/project"
python "C:/Users/21089/.codex/skills/matlab-automation/scripts/matlab_memory.py" append --project-root "D:/signal-system-work/project" --goal "user goal" --summary "completion summary"
```

Report requirements:

- Default path: `.codex-matlab/report.md` in the current project.
- Include time, goal, files changed, commands run, MATLAB path, run result, fixes, and remaining issues.
- Do not store secrets, licenses, API keys, or sensitive credentials.
