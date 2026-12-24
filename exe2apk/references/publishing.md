# Publishing the code without the game

Not legal advice; say so, and that a rebuilt game can still be taken down. Publish only when the user asks, and never the
APK, art, music, sounds, data files or the original's texts, nor links to them.

**Make a separate folder with a script** (`tools/make_public.py`) that copies only named files: sources, tools, build
script, README. An existing git history may hold assets from the first day.

- **The original's words are content too.** Replace each text that stands in the exe by a marker with its address and
  length, such as `@{address,length}`. A small `setup.py` checks the SHA-256 of the player's own exe, fills them in and
  makes the assets.
- `.gitignore` covers the original, assets, filled-in texts, builds, keys, APKs and tool folders such as `.claude`.
- README, short: what it is; unofficial; made with AI if so; the game is not included; what is needed; the commands.

**Before the first commit**

1. Follow the README in a fresh copy: setup, build, checks.
2. Search for names, email addresses, home folder paths, keys, and files that are not text.
3. If the user wants to stay private, commit with a neutral name
   and the account's own private address, shown on GitHub under Settings, Emails (`...@users.noreply.github.com`):
   `git -c user.name="..." -c user.email="..." commit ...`. Never a made-up address such as one at example.com: if
   somebody has added it to their account, GitHub shows that stranger as the author.
4. The user creates the repository and pushes. Check with `git ls-files` that nothing extra is tracked.

GitHub's search looks at a repository's name, description and topics, not its README.
