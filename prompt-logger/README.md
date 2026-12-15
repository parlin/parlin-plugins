# prompt-logger

Keeps a Markdown log of the prompts you type to Claude Code in a project, with timestamps.
Useful for showing others how something was built, or for finding that prompt that worked.

    /plugin install prompt-logger --marketplace parlin/parlin-plugins

**Nothing is logged until you turn it on in a project.** Ask Claude to "log my prompts", or run
`/prompt-logger:prompt-logger`. The prompts you have already typed in that session are added
too. Ask it to stop, and it stops.

The log ends up in `logs/log-prompts.md`:

```markdown
## 2026-12-15

### 21:59

is there a calendar format students can subscribe to?

### 22:16

yes go ahead and build it
```

## What is logged

- Everything you type, as you typed it, including messages sent while Claude is working.
- Names of people, social media handles, email addresses, phone numbers, postal addresses and
  Swedish personal identity numbers are replaced with `_____`.
- Not Claude's replies, skill texts, or messages from other agents.
- Not pasted text, which is replaced with `[pasted text left out]`.
- Not prompts containing `[private]`.

Read the file through before you share or push it. The redaction can miss a name, and it does
not cover company names or other confidential details.

## How names are found

Email addresses, phone numbers and identity numbers are found by patterns in the script. For
the rest, each prompt is sent to Claude Haiku through your own `claude` command, which counts
towards your usage. Haiku only points out what to hide; the script does the replacing, so your
wording is not changed.

If the check fails, for example when you are offline, the prompt is not logged. It is tried
again after the next reply. If a name is reported in a way that cannot be found in the prompt,
the whole prompt is left out, with a note in the log.

## Details

- New prompts are added each time Claude finishes a reply, and when a session ends.
- Edit or delete entries freely. They are not added back.
- Times are in your computer's time zone.
- To use another path, set `PROMPT_LOGGER_FILE` in the project's `.claude/settings.json` before
  turning logging on:

  ```json
  { "env": { "PROMPT_LOGGER_FILE": "docs/prompts.md" } }
  ```

- How far each session has been read is kept in `~/.claude/prompt-logger/state.json`, outside
  your project.
- Needs Python 3.9 or later and the `claude` command, no packages.

## Tests

    python3 -m unittest discover -s tests
