# cleepapp-audio [![Coverage Status](https://coveralls.io/repos/github/CleepDevice/cleepapp-audio/badge.svg?branch=master)](https://coveralls.io/github/CleepDevice/cleepapp-audio?branch=master)

Audio application for Cleep

This application is part of Cleep core and is installed by default. It can't be uninstalled.

## Drivers

This application installs following audio drivers:
* Default raspberry pi audio driver (bcm2835) to support audio out of the box
* Usb audio driver to support USB speakers

## Features

This module allows user to:
* select audio device
* configure playback volume (and capture volume when the selected driver supports it)
* test device audio by playing a default sound
* test audio recording when capture is available

