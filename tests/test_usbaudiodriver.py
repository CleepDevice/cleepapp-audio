# pylint: disable=protected-access
import logging
import unittest
from unittest.mock import Mock, patch

from cleep.libs.tests import lib
from cleep.libs.tests.common import get_log_level

from backend.usbaudiodriver import UsbAudioDriver

LOG_LEVEL = get_log_level()


class TestUsbAudioDriver(unittest.TestCase):
    def setUp(self):
        self.session = lib.TestLib()
        logging.basicConfig(
            level=LOG_LEVEL,
            format="%(asctime)s %(name)s:%(lineno)d %(levelname)s : %(message)s",
        )

    def tearDown(self):
        pass

    def init_session(self, card_name="UACDemoV10"):
        self.driver = UsbAudioDriver()
        self.driver.cleep_filesystem = Mock()
        self.driver._get_card_name = Mock(return_value=card_name)

        self.driver._on_registered()
        self.driver._cleep_audio = Mock()
        self.driver._cleep_audio.is_module_blacklisted.return_value = False
        self.driver._cleep_audio.unblacklist_module.return_value = True
        self.driver._cleep_audio.blacklist_module.return_value = True

    def test__get_card_name(self):
        self.driver = UsbAudioDriver()
        self.driver.cleep_filesystem = Mock()
        devices_names = [
            {
                "card_name": "Headphones",
                "card_desc": "bcm2835 Headphones",
                "device_name": "Headphones",
                "device_desc": "bcm2835 Headphones",
            },
            {
                "card_name": "UACDemoV10",
                "card_desc": "UACDemoV1.0",
                "device_name": "USB Audio",
                "device_desc": "USB Audio",
            },
        ]

        result = self.driver._get_card_name(devices_names)

        self.assertEqual(result, "UACDemoV10")

    def test__get_card_name_from_card_desc(self):
        self.driver = UsbAudioDriver()
        devices_names = [
            {
                "card_name": "Device",
                "card_desc": "Generic USB Audio Device",
                "device_name": "Device",
                "device_desc": "Output",
            },
        ]

        self.assertEqual(self.driver._get_card_name(devices_names), "Device")

    def test__get_card_name_uac_descriptor(self):
        self.driver = UsbAudioDriver()
        devices_names = [
            {
                "card_name": "UACDemoV10",
                "card_desc": "UACDemoV1.0",
                "device_name": "Audio",
                "device_desc": "UAC Demo",
            },
        ]

        self.assertEqual(self.driver._get_card_name(devices_names), "UACDemoV10")

    def test__get_card_name_card_not_found(self):
        self.driver = UsbAudioDriver()
        self.driver.cleep_filesystem = Mock()
        devices_names = [
            {
                "card_name": "Headphones",
                "card_desc": "bcm2835 Headphones",
                "device_name": "Headphones",
                "device_desc": "bcm2835 Headphones",
            },
        ]

        result = self.driver._get_card_name(devices_names)

        self.assertIsNone(result)

    def test_card_capabilities(self):
        self.init_session()

        playback, capture = self.driver.get_card_capabilities()

        self.assertTrue(playback)
        self.assertFalse(capture)

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__install(self, mock_asound):
        self.init_session()
        self.driver._cleep_audio.is_module_blacklisted.return_value = True

        self.assertTrue(self.driver._install())

        mock_asound.return_value.delete.assert_called()
        self.driver._cleep_audio.unblacklist_module.assert_called_with(UsbAudioDriver.KERNEL_MODULE)

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__install_already_allowed(self, mock_asound):
        self.init_session()
        self.driver._cleep_audio.is_module_blacklisted.return_value = False

        self.assertTrue(self.driver._install())

        self.assertFalse(self.driver._cleep_audio.unblacklist_module.called)

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__install_unblacklist_failed(self, mock_asound):
        self.init_session()
        self.driver._cleep_audio.is_module_blacklisted.return_value = True
        self.driver._cleep_audio.unblacklist_module.return_value = False

        with self.assertRaises(Exception) as cm:
            self.driver._install()
        self.assertEqual(str(cm.exception), "Unable to unblacklist USB audio kernel module")

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__uninstall(self, mock_asound):
        mock_asound.return_value.delete.return_value = True
        self.init_session()

        self.assertTrue(self.driver._uninstall())

        mock_asound.return_value.delete.assert_called()
        self.driver._cleep_audio.blacklist_module.assert_called_with(UsbAudioDriver.KERNEL_MODULE)

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__uninstall_asound_failed(self, mock_asound):
        mock_asound.return_value.delete.return_value = False
        self.init_session()

        with self.assertRaises(Exception) as cm:
            self.driver._uninstall()
        self.assertEqual(
            str(cm.exception),
            "Unable to delete asound.conf while uninstalling USB audio",
        )

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test__uninstall_blacklist_failed(self, mock_asound):
        mock_asound.return_value.delete.return_value = True
        self.init_session()
        self.driver._cleep_audio.blacklist_module.return_value = False

        with self.assertRaises(Exception) as cm:
            self.driver._uninstall()
        self.assertEqual(str(cm.exception), "Unable to blacklist USB audio kernel module")

    def test_is_installed(self):
        self.init_session()
        self.driver._cleep_audio.is_module_blacklisted.return_value = False

        self.assertTrue(self.driver.is_installed())

    def test_is_installed_blacklisted(self):
        self.init_session()
        self.driver._cleep_audio.is_module_blacklisted.return_value = True

        self.assertFalse(self.driver.is_installed())

    def test_refresh_card_name(self):
        self.init_session(card_name="OldCard")
        self.driver.alsa = Mock()
        self.driver.alsa.get_playback_devices.return_value = {
            1: {
                "name": "UACDemoV10",
                "desc": "UACDemoV1.0",
                "devices": {
                    0: {"name": "USB Audio", "desc": "USB Audio"},
                },
            }
        }
        # Use real matcher for this test
        self.driver._get_card_name = UsbAudioDriver._get_card_name.__get__(self.driver, UsbAudioDriver)

        result = self.driver.refresh_card_name()

        self.assertEqual(result, "UACDemoV10")
        self.assertEqual(self.driver.get_card_name(), "UACDemoV10")

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_enable(self, mock_asoundconf):
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.get_cardid_deviceid = Mock(return_value=(1, 1))
        self.driver.alsa = Mock()

        self.assertTrue(self.driver.enable())

        mock_asoundconf.return_value.delete.assert_called()
        mock_asoundconf.return_value.save_default_file.assert_called_with(1, 1)
        self.driver.alsa.save.assert_called()

    def test_enable_no_card_name(self):
        self.init_session(card_name=None)
        self.driver.refresh_card_name = Mock(return_value=None)
        self.driver.logger.error = Mock()

        result = self.driver.enable()

        self.assertFalse(result)
        self.driver.logger.error.assert_called_with("No USB audio found. Please connect device before enabling it")

    def test_enable_invalid_cardid_deviceid(self):
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.get_cardid_deviceid = Mock(return_value=(None, None))

        self.assertFalse(self.driver.enable())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_enable_asoundconf_saving_failed(self, mock_asoundconf):
        mock_asoundconf.return_value.save_default_file.return_value = False
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.get_cardid_deviceid = Mock(return_value=(1, 1))
        self.driver.alsa = Mock()

        self.assertFalse(self.driver.enable())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_disable(self, mock_asoundconf):
        mock_asoundconf.return_value.delete.return_value = True
        self.init_session()

        self.assertTrue(self.driver.disable())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_disable_asound_failed(self, mock_asoundconf):
        mock_asoundconf.return_value.delete.return_value = False
        self.init_session()

        self.assertFalse(self.driver.disable())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_is_enabled(self, mock_asoundconf):
        mock_asoundconf.return_value.exists.return_value = True
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.is_card_enabled = Mock(return_value=True)

        self.assertTrue(self.driver.is_enabled())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_is_enabled_asound_file_does_not_exist(self, mock_asoundconf):
        mock_asoundconf.return_value.exists.return_value = False
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.is_card_enabled = Mock(return_value=True)

        self.assertFalse(self.driver.is_enabled())

    @patch("backend.usbaudiodriver.EtcAsoundConf")
    def test_is_enabled_card_disabled(self, mock_asoundconf):
        mock_asoundconf.return_value.exists.return_value = True
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")
        self.driver.is_card_enabled = Mock(return_value=False)

        self.assertFalse(self.driver.is_enabled())

    def test__set_volumes_controls_prefers_speaker(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.alsa.get_simple_controls.return_value = ["Mic", "Speaker", "PCM"]

        self.driver._set_volumes_controls()

        self.assertEqual(self.driver.volume_control, "Speaker")
        self.assertIsNone(self.driver._volume_pattern)

    def test__set_volumes_controls_fallback_first(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.alsa.get_simple_controls.return_value = ["Foo", "Bar"]

        self.driver._set_volumes_controls()

        self.assertEqual(self.driver.volume_control, "Foo")

    def test_get_volumes(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.alsa.get_volume.return_value = 12
        self.driver.volume_control = "PCM"
        self.driver._volume_pattern = UsbAudioDriver.VOLUME_PATTERNS[0]

        result = self.driver.get_volumes()

        self.assertDictEqual(
            result,
            {
                "playback": 12,
                "capture": None,
            },
        )

    def test_resolve_volume_pattern_tries_channels(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.volume_control = "PCM"
        self.driver.alsa.get_volume.side_effect = [None, 40]

        pattern = self.driver._resolve_volume_pattern()

        self.assertEqual(pattern, UsbAudioDriver.VOLUME_PATTERNS[1])
        self.assertEqual(self.driver._volume_pattern, pattern)

    def test_resolve_volume_pattern_no_control(self):
        self.init_session()
        self.driver.volume_control = None

        self.assertIsNone(self.driver._resolve_volume_pattern())

    def test_resolve_volume_pattern_fallback_first(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.volume_control = "PCM"
        self.driver.alsa.get_volume.return_value = None

        pattern = self.driver._resolve_volume_pattern()

        self.assertEqual(pattern, UsbAudioDriver.VOLUME_PATTERNS[0])
        self.assertEqual(self.driver._volume_pattern, pattern)

    @patch("backend.usbaudiodriver.AudioDriver.get_device_infos", return_value={"playback": True, "capture": False})
    def test_get_device_infos_refreshes_card(self, mock_parent_infos):
        self.init_session()
        self.driver.refresh_card_name = Mock(return_value="UACDemoV10")

        result = self.driver.get_device_infos()

        self.driver.refresh_card_name.assert_called()
        mock_parent_infos.assert_called()
        self.assertEqual(result, {"playback": True, "capture": False})

    def test_set_volumes(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.alsa.set_volume.return_value = 34
        self.driver.volume_control = "VOL_CTRL"
        self.driver._volume_pattern = UsbAudioDriver.VOLUME_PATTERNS[0]

        result = self.driver.set_volumes(12, 34)

        self.assertDictEqual(
            result,
            {
                "playback": 34,
                "capture": None,
            },
        )
        self.driver.alsa.set_volume.assert_called_with("VOL_CTRL", UsbAudioDriver.VOLUME_PATTERNS[0], 12)
        self.assertFalse(self.driver.alsa.get_volume.called)

    def test_set_volumes_skip_none_playback(self):
        self.init_session()
        self.driver.alsa = Mock()
        self.driver.alsa.get_volume.return_value = 55
        self.driver.volume_control = "VOL_CTRL"
        self.driver._volume_pattern = UsbAudioDriver.VOLUME_PATTERNS[0]

        result = self.driver.set_volumes(None, None)

        self.assertDictEqual(
            result,
            {
                "playback": 55,
                "capture": None,
            },
        )
        self.assertFalse(self.driver.alsa.set_volume.called)
        self.driver.alsa.get_volume.assert_called_with("VOL_CTRL", UsbAudioDriver.VOLUME_PATTERNS[0])

    def test_require_reboot(self):
        self.init_session()

        self.assertFalse(self.driver.require_reboot())


if __name__ == "__main__":
    # coverage run --omit="*lib/python*/*","test_*" --concurrency=thread test_usbaudiodriver.py; coverage report -m -i
    unittest.main()
