#!/usr/bin/env python
# -*- coding: utf-8 -*-

import re
from cleep.libs.configs.etcasoundconf import EtcAsoundConf
from cleep.libs.drivers.audiodriver import AudioDriver


class UsbAudioDriver(AudioDriver):
    """
    Audio driver for USB audio devices (ALSA / snd-usb-audio).

    Tested hardware:
     * Mini external USB stereo speaker: https://thepihut.com/collections/raspberry-pi-usb-audio/products/mini-external-usb-stereo-speaker
    """

    KERNEL_MODULE = "snd-usb-audio"

    # Match USB / UAC descriptors in ALSA card/device names
    USB_DESC_PATTERN = re.compile(r"usb|uac", re.IGNORECASE)

    # Prefer volume-like simple controls when several exist
    PREFERRED_VOLUME_CONTROLS = (
        "Speaker",
        "Headphone",
        "PCM",
        "Master",
        "Playback",
    )

    # amixer channel key + percent regex (Mono first, then common stereo labels)
    VOLUME_PATTERNS = (
        ("Mono", r"\[(\d*)%\]"),
        ("Front Left", r"\[(\d*)%\]"),
        ("Front Right", r"\[(\d*)%\]"),
        ("Playback", r"\[(\d*)%\]"),
    )

    def __init__(self):
        """
        Constructor
        """
        AudioDriver.__init__(self, "USB audio device")

        self.asoundconf = None
        self.volume_control = ""
        self._volume_pattern = None

    def _on_audio_registered(self):
        """
        Audio driver registered
        """
        self.asoundconf = EtcAsoundConf(self.cleep_filesystem)

    def _get_card_name(self, devices_names):
        """
        Return card name

        Returns:
            string: card name or None if card not found
        """
        for device_name in devices_names:
            haystacks = (
                device_name.get("device_desc") or "",
                device_name.get("card_desc") or "",
                device_name.get("device_name") or "",
                device_name.get("card_name") or "",
            )
            for haystack in haystacks:
                if self.USB_DESC_PATTERN.search(haystack):
                    return device_name["card_name"]

        return None

    def get_device_infos(self):
        """
        Returns infos about device associated to driver (refreshes USB card first)
        """
        self.refresh_card_name()
        return AudioDriver.get_device_infos(self)

    def get_card_capabilities(self):
        """
        Return card capabilities

        Returns:
            tuple: card capabilities::

                (
                    bool: playback capability,
                    bool: capture capability
                )
        """
        # Scope: playback USB speakers (tested hardware). Capture not advertised.
        return (True, False)

    def _install(self, params=None):
        """
        Install driver

        Ensures the USB audio kernel module is allowed (not blacklisted) and
        clears a stale asound.conf. No userspace sound server is required:
        Cleep talks to the device through ALSA.

        Args:
            params (dict): additional parameters
        """
        self.asoundconf.delete()

        if self._cleep_audio.is_module_blacklisted(self.KERNEL_MODULE):
            if not self._cleep_audio.unblacklist_module(self.KERNEL_MODULE):
                raise Exception("Unable to unblacklist USB audio kernel module")

        return True

    def _uninstall(self, params=None):
        """
        Uninstall driver

        Clears asound.conf and blacklists snd-usb-audio so the driver can be
        re-installed from the system UI like other Cleep drivers.

        Args:
            params (dict): additional parameters
        """
        if not self.asoundconf.delete():
            raise Exception("Unable to delete asound.conf while uninstalling USB audio")

        if not self._cleep_audio.blacklist_module(self.KERNEL_MODULE):
            raise Exception("Unable to blacklist USB audio kernel module")

        return True

    def is_installed(self):
        """
        Is driver installed

        Returns:
            bool: True if USB audio kernel module is not blacklisted
        """
        return not self._cleep_audio.is_module_blacklisted(self.KERNEL_MODULE)

    def enable(self, params=None):
        """
        Enable driver
        """
        if not self.refresh_card_name():
            self.logger.error(
                "No USB audio found. Please connect device before enabling it"
            )
            return False

        # as the default driver and just in case, delete existing config
        self.asoundconf.delete()

        # create default /etc/asound.conf
        card_infos = self.get_cardid_deviceid()
        self.logger.debug("card_infos=%s", card_infos)
        if card_infos[0] is None:
            self.logger.error(
                'Unable to get alsa infos for card "%s"', self.get_card_name()
            )
            return False
        self.logger.debug(
            'Write to /etc/asound.conf values "%s:%s"', card_infos[0], card_infos[1]
        )
        if not self.asoundconf.save_default_file(card_infos[0], card_infos[1]):
            self.logger.error(
                'Unable to create /etc/asound.conf for soundcard "%s"',
                self.get_card_name(),
            )
            return False

        # force saving alsa conf (this will create asound.state if needed)
        self.alsa.save()

        return True

    def disable(self, params=None):
        """
        Disable driver

        Args:
            params (dict): additional parameters
        """
        self.logger.debug("Delete /etc/asound.conf and /var/lib/alsa/asound.state")
        if not self.asoundconf.delete():
            self.logger.error("Unable to delete asound.conf file")
            return False

        self.logger.debug("Driver disabled")
        return True

    def is_enabled(self):
        """
        Is driver enabled ?

        Returns:
            bool: True if driver enabled
        """
        self.refresh_card_name()
        card = self.is_card_enabled()
        asound = self.asoundconf.exists()

        return card and asound

    def _set_volumes_controls(self):
        """
        Set controls to control volumes
        """
        controls = self.alsa.get_simple_controls()
        self.volume_control = ""
        self._volume_pattern = None

        for preferred in self.PREFERRED_VOLUME_CONTROLS:
            for control in controls:
                if preferred.lower() in control.lower():
                    self.volume_control = control
                    break
            if self.volume_control:
                break

        if not self.volume_control and controls:
            self.volume_control = controls[0]

    def _resolve_volume_pattern(self):
        """
        Pick an amixer channel pattern that yields a volume for the current control.

        Returns:
            tuple: (channel_label, percent_regex) or None if no control configured
        """
        if not self.volume_control:
            return None

        if self._volume_pattern is not None:
            return self._volume_pattern

        for pattern in self.VOLUME_PATTERNS:
            volume = self.alsa.get_volume(self.volume_control, pattern)
            if volume is not None:
                self._volume_pattern = pattern
                return pattern

        # Fallback: keep first pattern so callers still attempt a set/get
        self._volume_pattern = self.VOLUME_PATTERNS[0]
        return self._volume_pattern

    def get_volumes(self):
        """
        Get volumes

        Returns:
            dict: volumes level::

                {
                    playback (float): playback volume
                    capture (float): capture volume
                }

        """
        pattern = self._resolve_volume_pattern()
        playback = None
        if self.volume_control and pattern:
            playback = self.alsa.get_volume(self.volume_control, pattern)

        return {
            "playback": playback,
            "capture": None,
        }

    def set_volumes(self, playback=None, capture=None):
        """
        Set volumes

        Args:
            playback (float): playback volume (None to disable update)
            capture (float): capture volume (None to disable update)

        Returns:
            dict: volumes level::

                {
                    playback (float): playback volume
                    capture (float): capture volume
                }

        """
        pattern = self._resolve_volume_pattern()
        playback_volume = None
        if self.volume_control and pattern:
            if playback is not None:
                playback_volume = self.alsa.set_volume(
                    self.volume_control, pattern, playback
                )
            else:
                playback_volume = self.alsa.get_volume(self.volume_control, pattern)

        return {
            "playback": playback_volume,
            "capture": None,
        }

    def require_reboot(self):
        """
        Require reboot after install/uninstall

        Returns:
            bool: True if reboot required
        """
        # Blacklist/unblacklist of snd-usb-audio typically needs a reboot/replug
        # to take effect when hardware is already present; keep False to match
        # previous behaviour and avoid forcing reboot on every toggle.
        return False
