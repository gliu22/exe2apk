# Publishing the code without the game

Not legal advice; say so, and that a rebuilt game can still be taken down even without the original's files. Publish
only when the user asks, and never the APK, the art, the music, sounds, data files or the original's texts. Don't offer
them privately or link to downloads either. One or two screenshots of the port are common, at a small risk.

**Make a separate folder with a script** (`tools/make_public.py`), so it can be made again after each change. Copying
by hand forgets something, and an existing git history may hold assets from the first day.

- Copy only named files: sources, tools, build script, README. Everything else stays out by default.
- **The original's words are content too.** Replace each run of text that stands in the exe by a marker holding its
  address and length, for instance `@{address,length}`. A small `setup.py` fills them again from the player's own exe, after
  checking its SHA-256.
- `setup.py` also makes all assets from the player's own installed game. So people can run the project and nobody
  needs files from you.
- `.gitignore` covers the original, assets, filled-in texts, builds, keys, APKs and tool folders such as `.claude`.
- README, short: what it is; unofficial, not connected with the makers; made with AI if so; the game is not included;
  what is needed; the commands; the original's copyright line; "open an issue" as the contact.

**Before the first commit**

1. Follow the README in a fresh copy: setup, build, checks. Compare the assets with the working project.
2. Search for names, email addresses, home folder paths, keys, and files that are not text.
3. Commit with a neutral name and address if the user wants to stay private:
   `git -c user.name="..." -c user.email="noreply@example.com" commit ...`
4. The user creates the repository and pushes. Check afterwards with `git ls-files` that nothing extra is tracked.

Search on GitHub looks at a repository's name, description and topics, not its README: put the game's names there.
