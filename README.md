# Mantuq film render

Render code for a short brand film by Mantuq Studio, built in Blender on GitHub Actions.

What is here: the scene code, the HTML that draws the on-screen text, the music composition code, the
assembly and check scripts, and the Mantuq logo.

What is not here: no font files and no third-party models. The runner fetches them from their original
sources at build time (Switzer from Fontshare, IBM Plex Sans Arabic from the Google Fonts repository, the
CC0 base character kit from its author's page).

Licences:
- Python and shell code: GPL-3.0-or-later (the scene code runs inside Blender and uses its API).
- The Mantuq name and logo (`logo.svg`), the on-screen text and the film itself: all rights reserved,
  Mantuq Studio. Not licensed for reuse.
