# CLAUDE.md — Audio Plugin Coder (APC)

> AI assistant guide for the `audio-plugin-coder` repository.
> Read this file before making any changes.

---

## Project Overview

**Audio Plugin Coder (APC)** is an AI-first, open-source framework for building professional VST3/AU/LV2/Standalone audio plugins using natural language and structured workflows. It combines JUCE 8, CMake, and domain-specific AI skill modules to guide agents through the complete plugin development lifecycle.

**Core stack:** C++20 · JUCE 8 · CMake 3.22+ · PowerShell 7+ · HTML5 Canvas (WebView) or Visage (C++ UI)

---

## Repository Structure

```
audio-plugin-coder/
├── .claude/                  # Claude Code config (rules, skills, workflows, templates)
│   ├── rules/                # Hard constraints (read before anything else)
│   ├── skills/               # Phase-specific domain knowledge modules
│   ├── workflows/            # Slash command orchestrators
│   ├── guides/               # Reference documentation
│   ├── templates/            # Code and config templates
│   └── troubleshooting/      # Auto-captured issue database
├── .agent/                   # Kilo agent config (mirrors .claude/)
├── .github/workflows/        # CI/CD: build-pr.yml, build-release.yml
├── _tools/                   # Git submodules
│   ├── JUCE/                 # JUCE 8 framework
│   ├── visage/               # Visage C++ UI framework (experimental)
│   └── pluginval/            # Plugin validation tool
├── common/                   # Shared C++ headers (VisageJuceHost.h)
├── design_library/           # Reusable WebView UI templates
├── docs/                     # Comprehensive developer documentation (13 docs)
├── plugins/                  # Plugin projects (one subdirectory per plugin)
├── scripts/                  # Build automation and validation scripts (PowerShell)
├── templates/                # C++ and CMake scaffolding templates
├── CMakeLists.txt            # Root build configuration
├── README.md                 # Main project documentation
└── CHANGELOG.md              # Version history
```

### Plugin Project Structure

Every plugin under `plugins/[Name]/` follows this layout:

```
plugins/[Name]/
├── .ideas/                   # Planning docs (Phase 1–2 outputs)
│   ├── creative-brief.md
│   ├── parameter-spec.md
│   ├── architecture.md
│   └── plan.md
├── Design/                   # UI assets with version prefixes
│   ├── v1-ui-spec.md
│   ├── v1-style-guide.md
│   ├── v1-test.html          # WebView preview (optional)
│   └── index.html            # WebView production UI
├── Source/                   # C++ source (no version prefixes here)
│   ├── PluginProcessor.h/cpp
│   ├── PluginEditor.h/cpp
│   └── VisageControls.h      # Visage only
├── Documentation/            # Auto-included in installer
├── Assets/
│   └── icon.ico              # Required for installer
├── CMakeLists.txt
├── status.json               # Project state — CRITICAL, always update
└── README.md
```

---

## Five-Phase Development Lifecycle

APC uses a **strict phase-gating system**. Never skip phases. Always verify `status.json` before proceeding.

| Phase | Trigger | Skill File | Output | State |
|-------|---------|-----------|--------|-------|
| 1 Dream | `/dream [Name]` | `.claude/skills/dream/SKILL.md` | `.ideas/creative-brief.md`, `parameter-spec.md`, `status.json` | `ideation_complete` |
| 2 Plan | `/plan [Name]` | `.claude/skills/plan/SKILL.md` | `.ideas/architecture.md`, `plan.md`; UI framework locked in `status.json` | `plan_complete` |
| 3 Design | `/design [Name]` | `.claude/skills/design/SKILL.md` | `Design/` files (versioned) | `design_complete` |
| 4 Implement | `/impl [Name]` | `.claude/skills/impl/SKILL.md` | `Source/` C++ files | `code_complete` |
| 5 Ship | `/ship [Name]` | `.claude/skills/ship/SKILL.md` | `dist/` installer/zip | `ship_complete` |

Other slash commands: `/new`, `/resume`, `/status`, `/test`, `/debug`

**After each phase:** load the corresponding SKILL.md and follow its instructions exactly. Stop after completing the phase output — do not auto-start the next phase.

---

## Critical Rules

### 1. Build System — The "One-Script" Rule

**NEVER** run `cmake`, `msbuild`, or `cl.exe` directly.
**ALWAYS** use the master build script from the repository root:

```powershell
.\scripts\build-and-install.ps1 -PluginName "MyPlugin"
```

All build operations must run from the **repository root**, never from inside `plugins/[Name]/`.

### 2. Shell — PowerShell Only

This is a **Windows 11 primary** project. Linux/macOS are CI targets.

- Use PowerShell syntax everywhere: `New-Item`, `Remove-Item`, `Copy-Item`
- **Forbidden:** `mkdir -p`, `rm`, `cp`, `ls` (Bash commands)
- Use backslashes (`\`) in PowerShell path strings

### 3. UI Framework — Locked at Plan Phase

The `status.json` field `ui_framework` is set during Phase 2 and must never change after that.

**Visage (Path A — Pure C++)**
- No HTML, CSS, or JavaScript files
- Custom controls extend `visage::Frame` with a custom `draw()` method in `Source/VisageControls.h`
- Headers: `#include "visage/app.h"` or `#include "visage/ui.h"` — never `visage/visage.h`
- Do not assume `visage::Knob` exists; implement custom widgets

**WebView (Path B — HTML5 Hybrid)**
- Requires `juce::WebBrowserComponent` and `juce::WebBrowserComponent::Options`
- Canvas-based UI (HTML5 Canvas API)
- Frontend assets must be inline or strictly relative
- JS interop via `window.__JUCE__` (no `juce` subfolder)
- Production UI at `Design/index.html`

### 4. State Management

Read `status.json` before executing any phase command. Use the PowerShell module:

```powershell
Import-Module .\scripts\state-management.ps1
Test-PluginState -PluginName "MyPlugin" -RequiredPhase "plan_complete"
Update-PluginState -PluginName "MyPlugin" -Phase "design_complete"
```

Key functions: `New-PluginState`, `Update-PluginState`, `Test-PluginState`, `Backup-PluginState`, `Restore-PluginState`

### 5. File Naming Conventions

- **Design files use version prefixes:** `v1-ui-spec.md`, `v2-style-guide.md`, `v3-test.html`
  - Keep all versions; use the latest for implementation
- **Source files have fixed names** (no version prefixes): `PluginProcessor.h/cpp`, `PluginEditor.h/cpp`
- **`status.json`** lives at the plugin root (not in a subdirectory)
- **Do not create** additional top-level files beyond the defined structure

---

## Platform-Specific Build Notes

### CMake Configuration (per platform)

```cmake
# Root CMakeLists.txt MUST include C language:
project(APC_System VERSION 1.0.0 LANGUAGES C CXX)

# Plugin CMakeLists — correct linking pattern:
juce_add_plugin(MyPlugin FORMATS VST3
    NEEDS_WEBVIEW2 ${NEEDS_WEBVIEW2}
    NEEDS_WEB_BROWSER ${NEEDS_WEB_BROWSER}
)
target_link_libraries(MyPlugin PRIVATE juce::juce_dsp juce::juce_gui_extra)
```

| Platform | WebView Flag | Notes |
|----------|-------------|-------|
| Windows | `NEEDS_WEBVIEW2 TRUE` | Static-links WebView2 SDK |
| Linux | `NEEDS_WEB_BROWSER TRUE` | Links webkit2gtk + GTK; **required** or GTK headers missing |
| macOS | neither | Uses system WKWebView |

### Linux CI Requirements

- Install `xvfb` for headless WebView builds
- VST3 builds: no xvfb needed
- LV2/Standalone builds: wrap with `xvfb-run`

### macOS Requirements

- Do **not** set `XCODE_ATTRIBUTE_ARCHS` per-target
- Use global CMake flag: `-DCMAKE_OSX_ARCHITECTURES="x86_64;arm64"`

---

## Supported Plugin Formats

| Format | Windows | macOS | Linux |
|--------|---------|-------|-------|
| VST3 | Yes | Yes | Yes |
| AU | No | Yes | No |
| LV2 | No | No | Yes |
| Standalone | Yes | Yes | Yes |
| CLAP | Planned | Planned | Planned |

---

## Troubleshooting System

APC has a self-improving issue database at `.claude/troubleshooting/known-issues.yaml`.

**Before troubleshooting any error:**
1. Search `known-issues.yaml` for matching error patterns
2. If found — apply the documented solution from `resolutions/[id].md`
3. If not found — attempt up to 3 fixes, then auto-capture the issue

**Auto-capture threshold:** 3 failed attempts OR >5 minutes on the same error.

Categories: `build`, `webview`, `packaging`, `dsp`, `ui`

Key solved issues: `cmake-001` (duplicate target), `webview-001–004` (path/crash), `linux-001` (GTK headers missing), `build-003` (permission denied), `vst3-002` (DAW detection).

---

## Design Library

Reusable WebView UI templates at `design_library/`:

| Template | Style | Colors | Best For |
|----------|-------|--------|----------|
| `amber-signal` | Warm, professional | #FF9500 orange | Dynamics, effects, metering |
| `neogrid-minimal` | Geometric, futuristic | #00F5FF cyan | Synths, modulators, utility |

Each template includes `index.html`, `style.css`, `script.js`, `design-system.json`, and `README.md`.

---

## Git Submodules

```
_tools/JUCE       → https://github.com/juce-framework/JUCE
_tools/visage     → https://github.com/VitalAudio/visage
_tools/pluginval  → https://github.com/Tracktion/pluginval
```

Initial clone:
```powershell
git clone --recursive https://github.com/Noizefield/audio-plugin-coder.git
```

Or after a plain clone:
```powershell
.\scripts\setup.ps1
```

---

## Key Scripts Reference

| Script | Purpose |
|--------|---------|
| `scripts/build-and-install.ps1` | **Master build** — always use this |
| `scripts/state-management.ps1` | State tracking module (import before use) |
| `scripts/setup.ps1` | Initialize repo and submodules |
| `scripts/preview-design.ps1` | Preview UI (Visage mockup or WebView HTML) |
| `scripts/backup.ps1` / `rollback.ps1` | State backup and restore |
| `scripts/system-check.ps1` | Verify build environment |
| `scripts/pluginval-integration.ps1` | Plugin validation |
| `scripts/create-windows-installer.ps1` | Windows installer generation |

---

## Documentation

Full developer docs in `docs/`:
- `plugin-development-lifecycle.md` — detailed phase guide
- `command-reference.md` — all slash commands
- `build-system.md` — CMake and build protocols
- `webview-framework.md` — HTML/Canvas UI development
- `state-management-deep-dive.md` — state system architecture
- `troubleshooting-guide.md` — common issues and fixes
- `github-actions.md` — CI/CD documentation

---

## Anti-Hallucination Checklist

Before generating any code or commands, verify:

- [ ] Read `plugins/[Name]/status.json` to confirm current phase and `ui_framework`
- [ ] If Visage: no HTML/CSS/JS files, no `juce::WebBrowserComponent`
- [ ] If WebView: use Canvas API, load via `juce::WebBrowserComponent`
- [ ] All PowerShell commands use `\` paths and PS cmdlets (not Bash)
- [ ] Build commands use `build-and-install.ps1` from repo root
- [ ] Design files include version prefix; Source files do not
- [ ] `status.json` is updated after completing each phase
- [ ] Phase gating is respected — do not skip phases
- [ ] Check `known-issues.yaml` before attempting any troubleshooting
