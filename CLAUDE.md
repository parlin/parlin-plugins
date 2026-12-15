# parlin-plugins

A **Claude Code plugin marketplace** - the repo *is* the distributable.
`.claude-plugin/marketplace.json` lists every plugin; each subdirectory is one plugin.

This repo is public: marketplace users read these files. Keep private notes and
plans in `context/` (gitignored).

## Layout

    .claude-plugin/marketplace.json     # marketplace manifest - lists all plugins
    <plugin>/.claude-plugin/plugin.json # per-plugin manifest
    <plugin>/skills/<skill>/SKILL.md    # the actual behavior
    backlog-tool/src/backlog_tool/      # the largest plugin, with real code (Python)
        model.py                        #   parsing + writing, no Textual import
        cli.py                          #   non-interactive commands + entry point
        tui.py                          #   the Textual app
    backlog-tool/tests/                 # stdlib unittest, no dependencies

Plugins: `backlog-tool` (Textual TUI + skill), `apple-dev` (build-to-phone,
testflight), `deployed-artifacts` (list live deploys), `crm-tool` (markdown CRM -
skill + templates, no code), `render-doc` (Markdown to A4 PDF via headless Chrome),
`prompt-logger` (hooks + skill that log typed prompts to Markdown).

A skill's frontmatter `description` is what makes Claude trigger it - write it as
"use when the user…" phrasing, not as a summary.

## backlog-tool: design intent

Read this before changing its behavior - these are goals, not accidents.

A nimble but powerful task manager living in the terminal and inside the user's
project, so they can stay in the terminal instead of switching to another app.

- **Plain markdown, conventional layout.** Tasks and plans are individual `.md`
  files with intuitive names. This is deliberate: the structure is already familiar
  to AI agents, so the files *are* the integration surface - no API needed. Keep
  backlogs greppable, diffable, and versioned next to the code.
- **Two front ends, one data layer.** The TUI is for the human; the subcommands
  (`list`/`show`/`set`/`add`/`next-id`/`themes`/`check`/`migrate`) are for agents and scripts.
  Both write through `model.py`, so neither can invent its own file format. Add behavior to the
  model, not to one front end.
- **Three axes, deliberately different in kind.** *Timing* (now/next/later/maybe) and *status*
  are closed vocabularies the tool validates. A *theme* is free-form and undeclared - it exists
  because a feature uses it, which is why the picker offers "new theme…" and folds case variants
  into the existing spelling. Don't add a themes registry; one source of truth is the point.
- **Arrow keys or mouse.** Both navigation modes are supported; don't regress either.
- **Shortcuts for everything** - keyboard-first, documented in the plugin README.

## Gotchas

- **backlog-tool's version lives in THREE places** - bumping one is not enough:
  `backlog-tool/pyproject.toml`, `backlog-tool/.claude-plugin/plugin.json`, and the
  `backlog-tool` entry in `.claude-plugin/marketplace.json`. These drifted once
  already (pyproject shipped 1.1.1 while both manifests still said 1.0.0).
- **crm-tool's and render-doc's versions live in TWO places each** - `crm-tool/.claude-plugin/plugin.json`
  and the matching entry in `.claude-plugin/marketplace.json`. (Two, not three like
  backlog-tool: neither plugin has a pyproject.toml.)
- `context/` is gitignored repo-wide - that's where private plans/notes go. It is
  also the dir the backlog skill scaffolds, so don't run `backlog --init` here and
  expect tracked output.
- Author name is `Par Lindhe` in all manifests. Keep new plugins consistent.
- **Old backlogs must keep loading.** `Timing` was `Category` until 1.9.0, and other people have
  1.7-era backlogs on disk from the marketplace. `**Category:**` is still read, the five-column
  table still parses, `-c/--category` is still accepted, and `backlog migrate` converts in place.
  `parse_table_row` reads the row **from the right** (File, Status, Timing) because those fields
  have closed vocabularies - a pipe in a feature name cannot shift them. Test both layouts.
- **Old backlog locations must keep loading too.** Since 1.11.0 a new backlog goes in
  `context/backlog/`, but many projects have one at `context/backlog.md`. With no `--dir`,
  `default_backlog_dir()` picks `context/backlog/` if it holds a `backlog.md`, else `context/`;
  never drop that fallback. `backlog relocate` moves an old one over on request.
- **prompt-logger must stay off by default.** Its hooks run in every project once the plugin is
  installed, so they may only write where the marker comment in the log file says logging is on.
  It must also never log a prompt whose names could not be checked. Its version lives in two
  places, like render-doc's. Tests: `cd prompt-logger && python3 -m unittest discover -s tests`.
- **backlog-tool and prompt-logger have tests; the other plugins do not.** Before shipping a
  change to backlog-tool: `cd backlog-tool && python3 -m unittest discover -s tests -t .` (stdlib unittest, no
  dependencies; the TUI cases skip themselves when Textual is missing). No linter, no CI -
  everything else is still verified by running it and looking.
- **`backlog list` must never import Textual.** That is the point of the model/cli/tui split,
  and `tests/test_backlog.py::ImportLaziness` fails if a stray top-level import breaks it.
  Note the entry point is `backlog_tool.cli:main`, so `__init__.py` has to stay thin too -
  importing a submodule imports its parent package.

## backlog-tool dev loop

Editing the TUI source has no effect until reinstalled - `backlog` runs from pipx,
not from this repo:

    pipx install --force ./backlog-tool
    backlog --init     # scaffold a context/backlog/ backlog in the cwd
    backlog            # run TUI against ./context/backlog (or a legacy ./context)

## Publishing

Pushing to `main` is what publishes to marketplace users - there is no build or
release step. Push deliberately.
