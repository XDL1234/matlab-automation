# MATLAB Automation Skill

Codex skill for reliable MATLAB project automation: environment detection, batch execution, `checkcode` validation, log-driven debugging, and cross-session project memory.

[![Skill](https://img.shields.io/badge/Codex-Skill-111827?style=flat-square)](SKILL.md)
[![MATLAB](https://img.shields.io/badge/MATLAB-batch%20automation-0076A8?style=flat-square)](https://www.mathworks.com/products/matlab.html)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](scripts/)

## Why This Exists

MATLAB work inside coding-agent sessions often fails for boring reasons: the executable path is rediscovered repeatedly, project paths are inconsistent, `checkcode` is run manually, logs are scattered, and previous debugging context is lost between sessions.

This skill turns that into a repeatable workflow:

- Detect and persist a working `matlab.exe` path.
- Run MATLAB through `-batch` with the project tree on the MATLAB path.
- Capture logs under `.codex-matlab/logs/`.
- Re-detect MATLAB once when an environment-like failure occurs.
- Maintain `.codex-matlab/report.md` so future sessions can recover context.

## Repository Layout

```text
matlab-automation/
|-- SKILL.md
|-- agents/
|   `-- openai.yaml
|-- references/
|   `-- matlab-debugging.md
`-- scripts/
    |-- matlab_env.py
    |-- matlab_runner.py
    `-- matlab_memory.py
```

Local runtime state is intentionally ignored:

- `state/env.json`: machine-specific MATLAB path cache.
- `.codex-matlab/`: per-project logs and report memory.
- `__pycache__/` and `*.pyc`: Python runtime cache.

## Install

Clone or copy this folder into your Codex skills directory:

```powershell
git clone https://github.com/XDL1234/matlab-automation.git "$env:USERPROFILE/.codex/skills/matlab-automation"
```

Codex discovers the skill from `SKILL.md`. The skill does not install MATLAB, activate licenses, or download toolboxes.

## Quick Start

Detect or read the MATLAB executable:

```powershell
python "scripts/matlab_env.py" get
```

Run a MATLAB entry script from a project:

```powershell
python "scripts/matlab_runner.py" --project-root "D:/path/to/project" --entry "src/main.m" --checkcode
```

Append project memory after a run:

```powershell
python "scripts/matlab_memory.py" append `
  --project-root "D:/path/to/project" `
  --goal "debug MATLAB pipeline" `
  --summary "fixed path handling and verified batch run"
```

Read project memory at the start of a later session:

```powershell
python "scripts/matlab_memory.py" read --project-root "D:/path/to/project"
```

## Command Reference

### `matlab_env.py`

```powershell
python "scripts/matlab_env.py" get
python "scripts/matlab_env.py" detect
python "scripts/matlab_env.py" redetect
python "scripts/matlab_env.py" validate --matlab-exe "D:/MATLAB/R2021b/bin/matlab.exe"
```

Discovery order:

1. `MATLAB_EXE` environment variable.
2. Saved local `state/env.json`.
3. Known Windows install paths such as `D:/MATLAB/*/bin/matlab.exe`.

### `matlab_runner.py`

```powershell
python "scripts/matlab_runner.py" `
  --project-root "D:/path/to/project" `
  --entry "src/main.m" `
  --checkcode `
  --timeout 600
```

Runner behavior:

- Executes MATLAB with `-batch`.
- Runs from the project root.
- Adds `addpath(genpath(projectRoot))`.
- Writes UTF-8 logs under `.codex-matlab/logs/`.
- Retries once after MATLAB re-detection for environment-like failures.

### `matlab_memory.py`

```powershell
python "scripts/matlab_memory.py" read --project-root "D:/path/to/project"
python "scripts/matlab_memory.py" append --project-root "D:/path/to/project" --goal "..." --summary "..."
```

The report is stored in:

```text
<project-root>/.codex-matlab/report.md
```

## Validation

Validate the skill metadata with Codex's skill validator:

```powershell
python "$env:USERPROFILE/.codex/skills/.system/skill-creator/scripts/quick_validate.py" "$env:USERPROFILE/.codex/skills/matlab-automation"
```

Expected result:

```text
Skill is valid!
```

## Design Notes

- Keep the skill small and deterministic: scripts do the fragile work, `SKILL.md` describes the workflow.
- Do not commit local MATLAB paths, logs, reports, licenses, credentials, or generated caches.
- Treat ordinary MATLAB project validation as `checkcode` plus batch execution unless MATLAB Compiler (`mcc`) is explicitly required.
- Diagnose from logs first; avoid guessing around syntax, path, dimension, toolbox, license, and headless graphics failures.
