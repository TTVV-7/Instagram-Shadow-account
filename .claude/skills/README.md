# Instagram skills for the daily World Drive Reel

ig-reel, ig-caption and ig-human come from
https://github.com/Jakeschincariol/instagram-agent-skill (MIT, commit d03c56b, see
LICENSE-instagram-agent-skill). Copied unchanged. Their Python scripts use only the
standard library, make no network calls and read no keys (checked Dec 18, 2026).

How the daily Reel uses them (the task's own format rules win where they differ):
- `cp .claude/skills/voice.md ~/.claude/instagram/voice.md` first, so the skills never ask for a voice profile.
- ig-reel: write 3 opening VO lines from different hook formulas (hooks.json), rank them with
  `python3 -I .claude/skills/ig-reel/hookscore.py hooks.txt`, and time the VO with
  `python3 -I .claude/skills/ig-reel/beats.py vo.txt --target <seconds>`. The score is a second opinion:
  the Dec 15 winning line scores "weak" (35), so never drop the proven FORMAT A line for a score alone.
- ig-caption: lint the caption's first line with `python3 -I .claude/skills/ig-caption/caption.py caption.txt`
  (the hook must land in the first 125 characters). Keep the task's 6-8 hashtags and comment prompt.
- ig-human: run `python3 -I .claude/skills/ig-human/detect.py` on the VO and caption and fix what it flags.
