# Delivering: always a preview in the conversation

A render nobody plays did not happen. After every render you want judged, put the audio in front of the
person as something they can press play on.

## How, by where you are running

1. **Your host has a tool for sending or presenting a file to the user** (Claude's apps: `SendUserFile`; other
   agents: their attach, present or upload tool). Send `result.paths["mp3"]`, with one line saying what it is
   and how long. In Claude's apps an mp3 sent this way shows an audio player in the chat.
2. **Your host can show an HTML page or artifact** but not an audio file: make a player page and show that.

   ```bash
   python -m tymbal player out/my_track/my_track.mp3 --title "Dramatic bed" --subtitle "0:30 · D minor · 120 BPM"
   ```

   The page is one self-contained file with the audio inside it; nothing is loaded from the network.
3. **Terminal only**: make the player page as above, give its path, and offer to open it (`open file.html` on
   macOS, `xdg-open` on Linux). Do not play audio on the person's speakers without being asked.

For video, send the muxed mp4 the same way (`deliver/video.md`). If your host cannot show video, send the mp3
and say where the mp4 is.

## What to say with it

Three things, in this order:

1. What it is: length, tempo, key, style, and the form in one line ("quiet opening, build from 0:08, hit at 0:24").
2. What you measured: loudness, true peak, and that the report has no problems, or which remain.
3. What is unheard or uncertain: "I have not listened to this", any new sound that no person has approved,
   any choice you made that the brief left open.

Then ask one specific question if you need direction ("more drums, or keep it this sparse?"), not "what do you think?".

## Iterating

- Change one thing per round when the person gives one note. Re-render: only the changed tracks are rebuilt.
- Send the new version as a new file name (`_v2`) so they can compare.
- Render each piece into its own folder (`--out out/<name>`), next to the session file.
- Keep the session file; it is the project. Stems are in `out/<name>/stems/` if they want to mix elsewhere.
