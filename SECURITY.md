# Security

offpalette reads and writes local files only. It makes a network request in two cases, both opt-in: `build --verify-fonts` and `doctor --online` contact fonts.googleapis.com. `handoff` runs Node with Taste Skill's own script and arguments built from your palette (passed as a list, never through a shell). `lint` only reads the files you point it at.

Report a vulnerability by opening a private security advisory on the repository, not a public issue. Expect a first reply within a week.
