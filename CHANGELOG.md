# Changelog — `FlapPyBird-Android`

## [2.3.0] - 2027-01-02
- Replaced golden title, buttons, and yellow icon rim with crisp white title, sky-blue/leaf-green/coral buttons, soft cream settings card, and standard red/white itch.io icon.

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Complete version control & release governance (`.gitignore`, `.gitattributes`, `VERSIONING.md`, `CONTRIBUTING.md`, `CHANGELOG.md`).

## [2.2.0] - 2026-12-30

### Changed & Fixed
- Seamless edge-to-edge sky-blue top and sandy-ground bottom wings (zero black letterbox bars or seams).
- Removed Flappy Bird from the Main Menu background.
- `RETRY` on Game Over now returns to the Get Started (`welcome`) screen before launching active play.
- Removed `pygame.RESIZABLE` and added unified `_rebind_display()` on resume in all game states so locking/unlocking the phone no longer shrinks the game into 4 black bezels.

## [2.1.0] - 2026-12-30

### Changed & Added
- Glossy 3D sky-arcade buttons with press-sink feel
- Added UI `click.ogg` SFX on menu and settings taps

### Fixed (CI)
- Replaced missing `curl`/`unzip` with Python stdlib `urllib.request` + `zipfile` in `.github/workflows/build.yml` for reliable automated itch.io deploys inside `kivy/buildozer:latest`.

## [2.0.0] - 2026-12-29

### Added
- Bespoke pixel-art `itch.io` & `GitHub` buttons
- Full publication assets & store copy
- Live GitHub Releases & itch.io automated deploys

## [1.0.0]

- Initial Android port packaged with Buildozer + `pygame-ce`.
