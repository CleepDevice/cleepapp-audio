# Changelog

## [3.0.0] - 2026-12-06

### Fixed
- Repair unit test after security hardening
- Allow `None` volumes in `set_volumes` (playback-only devices no longer fail validation)
- Skip ALSA volume update when playback is `None` in bcm2835/USB drivers
- Harden `select_device` restore when enabling the new driver fails
- Fix typo in select-device error message
- Drop blocking `sleep(5)` in `test_recording` (resource grant is async; sleep did not wait for completion)
- Hide capture volume / test-recording controls when capture is unavailable
- Match bcm2835 card names with `re.search` (ALSA desc may not start with the chip name)

### Changed
- Call `raspberry_pi_infos()` once during `_configure` (was probed three times)
- Frontend: align `config-select` with primitive driver-name values and modern init/watch patterns
- Frontend: merge playback + capture device lists in the device selector
- USB driver: drop PulseAudio install; manage `snd-usb-audio` via CleepAudio blacklist
- USB driver: use AudioDriver.refresh_card_name() on enable/config (USB hotplug)
- USB driver: broader USB/UAC card detection and more resilient volume control/pattern selection
- Add black/isort pre-commit hooks (same setup as cleepapp-system)
- Raise backend unit-test coverage to 100% (`_configure` paths, USB volume pattern/device infos, resource handlers)
- Add `.codacy.yml` to ignore Sphinx/docs, changelog markdownlint, and AngularJS prettier noise

## [2.2.0] - 2024-09-30

### Fixed
- Tests

## [2.1.1] - 2023-03-10

### Fixed
- Change log level from error to info when audio driver can't be loaded at startup (surely no hardware)
- Move default sound files from core in brand new assets directory
- #1386 error installing "usb audio driver" issue

### Changed
- Improve unit tests

## [2.1.0] - 2022-01-16

### Changed
- Update app and bcm driver after core changes on audiodriver
- Improvement to avoid app crash while loading invalid driver
- Restart Cleep after new audio device has been selected (this allow reset Gstreamer context)
- Improve code coverage

### Added
* Add USB driver to handle USB audio hardware

## [2.0.4] - 2021-06-02

* Update driver stuff after core changes

## [2.0.3] - 2021-05-04

* Fix tests

## [2.0.2] - 2021-04-12

* Fix tests
* Improve code quality (lint)

## [2.0.1] - 2020-12-20

* Fix module configuration

## [2.0.0] - 2020-12-13

* Migrate to Python3
* Update after core changes
* Clean and optimize code
* Add unit tests

## [1.0.0] - 2019-10-08

* First official release
