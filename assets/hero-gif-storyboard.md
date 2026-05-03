# Hero GIF Storyboard — vibecodingisold V1.0

> 15-25 second GIF for the README hero slot. Shows the workflow end-to-end: install -> init -> output. Yusuf executes the capture; this storyboard is the script.

## Tools

**Primary recommendation (Windows — Yusuf's stack):** [ScreenToGif](https://www.screentogif.com/) — free, open source, native Windows recorder + frame editor + GIF encoder in one app. Capture a window region, edit frame-by-frame (delete dead frames, crop trailing whitespace), export with built-in optimizer.

**macOS alternative:** [Kap](https://getkap.co/) — free, open source, can export GIF or MP4. Pair with [Gifski](https://gif.ski/) for high-quality GIF compression if file size is a problem.

**Cross-platform terminal-only fallback:** [asciinema](https://asciinema.org/) + [agg](https://github.com/asciinema/agg) — record terminal as `.cast` file, convert to GIF. Smaller file size than screen-capture but loses cursor smoothness; only use if window-region capture isn't an option.

**Post-capture compression (any tool):** install [gifsicle](https://www.lcdf.org/gifsicle/) and run:

```bash
gifsicle -O3 --lossy=80 --colors 128 input.gif -o assets/hero-demo.gif
```

Aim for under 2 MB (GitHub auto-loads inline; >5 MB may stall on slow connections).

## Capture target

| Setting | Value |
|---|---|
| Frame | Terminal window only (no taskbar, no other windows) |
| Resolution | 700 to 900 px wide max (GitHub READMEs render at ~700px on desktop, smaller on mobile) |
| Font | Cascadia Code 14pt or Fira Code 13pt (anything with clear monospace glyphs at small sizes) |
| Theme | Dark terminal theme — better contrast on GitHub's light AND dark mode rendering |
| Duration | 15-25 seconds total |
| Frame rate | 12-15 fps is enough for terminal text; higher just inflates file size |
| Output filename | `assets/hero-demo.gif` |
| Target size | <2 MB after gifsicle compression |

## Storyboard (frame-by-frame)

| Time | Action | Key visual |
|---|---|---|
| 0:00 | Empty terminal, prompt visible | `C:\my-saas-project>` (or similar generic path — see Avoid section) |
| 0:01 | Type `/plugin marketplace add 0zoriginals/vibecodingisold` | text typing visible, character-by-character |
| 0:03 | Marketplace add confirmation appears | "Marketplace 'vibecodingisold' added" |
| 0:04 | Type `/plugin install vibecodingisold@vibecodingisold` | text typing visible |
| 0:06 | Install confirmation | "Plugin installed: vibecodingisold (3 commands available)" |
| 0:08 | Type `/vibecodingisold:init` | text typing visible |
| 0:10 | Profile auto-detect output appears | "Detected profile: b2b-saas-web (264 items active)" |
| 0:13 | PLAN-REQUIREMENTS.md generation message | "Writing PLAN-REQUIREMENTS.md (264 items, 7 roles)..." |
| 0:16 | Done message + file path | "Created PLAN-REQUIREMENTS.md (1743 lines, 264 items, 6 numerical contracts)" |
| 0:18 | (Optional) brief glimpse of file open in editor pane showing item structure | first 2-3 items visible before fade |
| 0:22 | END frame: terminal idle with hint | "Next: pass PLAN-REQUIREMENTS.md to your planning tool of choice" |

Frames 0:00, 0:08, 0:16, and 0:22 are the load-bearing ones — make sure each holds for at least 1.0 second so the eye can land. Trim aggressively between them; nobody wants to watch the prompt blink.

## Avoid

- **Duration over 30 seconds.** Hero GIFs that loop too slowly get scrolled past. 15-25s is the sweet spot.
- **Personal paths in the prompt.** Replace `C:\Users\SYusu\Desktop\REPOS\my-real-project>` with `C:\my-saas-project>` or `~/my-saas-project$`. Username, vault paths, and real project names leak unnecessarily.
- **Audio cues or music.** GIFs have no audio track — never plan for it. If you want sound, ship MP4 separately and link it; keep the README hero a GIF.
- **Cursor trails or click-effects from screen-recording tools.** ScreenToGif has a "highlight cursor" toggle — turn it OFF for terminal captures. The cursor adds noise without information.
- **Aggressive lossy compression that smears the text.** Cascadia/Fira Code at 14pt should remain crisp after `gifsicle -O3 --lossy=80`. If text looks fuzzy, drop `--lossy` to 60 and re-encode.
- **Branded terminal themes (Hyper, Warp marketing wallpaper).** Stick to a clean built-in theme — Windows Terminal "One Half Dark" or "Solarized Dark" are safe defaults. Avoid anything that makes the GIF look like an ad for the terminal emulator.
- **Multiple tabs / split panes in shot.** Single pane, single command flow. Distraction kills demo clarity.
- **Live typing speed.** Recording your real keystrokes is too slow. Use ScreenToGif's "edit frame delays" feature to compress typing animation to 50-80ms per character — feels natural, watches faster.

## File-naming + Embed

After capture: place the file at `assets/hero-demo.gif`. README will embed with:

```markdown
<p align="center">
  <img src="assets/hero-demo.gif"
       alt="vibecodingisold demo: install plugin, run init, get PLAN-REQUIREMENTS.md with 264 items"
       width="700">
</p>
```

(Worker J handles the README embed wiring — your job is the storyboard + tool guide only. Once you upload `hero-demo.gif`, ping Worker J or do it inline.)

## Re-capture trigger

Re-record the hero GIF when ANY of the following changes substantively:

- The `/plugin marketplace add` or `/plugin install` command path changes (e.g., marketplace re-namespaced, official Anthropic registry adoption)
- `/vibecodingisold:init` output format changes (new fields in the auto-detect block, different file count, different line count)
- A new default profile is added that would auto-detect as the demo target
- Major version bump (V1.x -> V2) — items count changes from 314, role count changes from 7, or profile count changes from 6
- Brand voice / terminal-prompt convention changes for the README hero slot

If only minor wording in the install confirmation changes, do NOT re-record — the GIF is a directional demo, not a literal transcript.
