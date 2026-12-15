---
name: prompt-logger
description: Keep a Markdown log of the prompts the user types to Claude Code in a project, with timestamps. Use when the user asks to "log my prompts", "save my prompts", "keep a prompt log", "start the prompt logger", "logga mina promptar", wants to show others which prompts built something, or asks to stop, pause or check prompt logging, or where the prompt log is.
allowed-tools: Read, Edit, Bash
---

# Prompt logger

The plugin's hooks add new prompts to `logs/log-prompts.md` in the project root after each
reply, but only in projects where logging has been turned on. Run the commands from the
project root.

## Turn it on

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/prompt_logger.py" on --session "${CLAUDE_SESSION_ID}"
```

This also adds the prompts typed so far in this session. Leave out `--session …` if the user
only wants prompts from now on.

Then tell the user:

- where the log is
- that names of people and contact details are replaced with `_____`
- that a prompt containing `[private]` is not logged, and that pasted text is left out
- that the file should still be read through before it is shared or pushed: the redaction can
  miss a name, and company names and other confidential details are not redacted

If the command says some prompts could not be checked for names, run it again to retry.

## Stop, or check

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/prompt_logger.py" off
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/prompt_logger.py" status
```

`off` keeps the file. Turning logging on again continues in the same file.

## Good to know

- Do not write prompts into the log by hand; the hook does it. Editing or removing entries is
  fine, and they are not added back.
- When a prompt is missing from the log, the name check probably failed (offline, or a usage
  limit). It is tried again after the next reply.
- All sessions in the project share one log. Under each heading is a comment,
  `<!-- prompt session=ID time=UTC -->`. Use it when the user wants only some sessions, for
  example to make a copy to share; this session is `${CLAUDE_SESSION_ID}`. Never remove the
  comments from the log itself.
- Keep the `<!-- prompt-logger: … -->` comment in the file. It is the on/off switch.
- For another path, set `PROMPT_LOGGER_FILE` (relative to the project root) under `env` in the
  project's `.claude/settings.json` before turning logging on.
