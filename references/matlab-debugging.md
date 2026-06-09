# MATLAB Debugging Reference

Use this reference when `matlab_runner.py` returns a non-zero exit code or a MATLAB stack trace.

## Diagnosis Order

1. Parse or syntax errors: fix the file and line shown in the stack trace first.
2. Undefined function or variable: check spelling, function file names, and whether `addpath(genpath(projectRoot))` should expose the file.
3. Path and data errors: verify relative paths are rooted at the project directory used by the runner.
4. Matrix dimensions: inspect sizes near the failing operation with small diagnostic `disp(size(x))` calls if needed.
5. Toolbox/license/headless errors: report the missing toolbox, license, or graphics limitation instead of inventing a code workaround.

## Batch Execution

Prefer `matlab.exe -batch` for automation. Keep commands non-interactive. Avoid `input`, modal dialogs, and GUI-only workflows in automated runs.

When scripts produce figures, save them explicitly with `saveas`, `exportgraphics`, or equivalent. Use deterministic output paths under the project where practical.

## Encoding And Paths

Windows projects may include Chinese paths. Python scripts in this skill write UTF-8 logs and call MATLAB with argument lists instead of shell-joined strings. In MATLAB, quote paths with single quotes and escape embedded single quotes by doubling them.

## Compile Meaning

For ordinary `.m` projects, treat compile validation as static checking plus batch execution:

- `checkcode` for `.m` files.
- Running the project entrypoint through `matlab_runner.py`.

Use MATLAB Compiler (`mcc`) only when the project or user explicitly requires a standalone executable and the local installation supports it.
