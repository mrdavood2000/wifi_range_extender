import os
import stat
import tempfile
import unittest
from unittest import mock

from extender import config, hotspot, sync, uplink

UPLINK = config.Network("Home Network", "uplink-pass-1")
HOTSPOT = config.Network("intel_extender", "hotspot-pass-1")
SETTINGS = config.Settings(UPLINK, HOTSPOT)


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)


class ConfigTest(TempDirTest):
    def test_round_trip(self):
        config.save(SETTINGS, self.path("config"))
        self.assertEqual(config.load(self.path("config")), SETTINGS)

    def test_reads_the_2022_file_format(self):
        with open(self.path("config"), "w") as f:
            f.write("Home\nuplink-pass-1\nintel_extender\nhotspot-pass-1")  # no final newline
        loaded = config.load(self.path("config"))
        self.assertEqual(loaded.uplink, config.Network("Home", "uplink-pass-1"))
        self.assertEqual(loaded.hotspot, HOTSPOT)

    def test_short_file_is_an_error(self):
        with open(self.path("config"), "w") as f:
            f.write("only\ntwo\n")
        with self.assertRaises(ValueError):
            config.load(self.path("config"))

    def test_check(self):
        self.assertEqual(config.check(UPLINK), [])
        self.assertTrue(config.check(config.Network("", "longenough")))
        self.assertTrue(config.check(config.Network("x" * 33, "longenough")))
        self.assertTrue(config.check(config.Network("ok", "short")))
        self.assertTrue(config.check(config.Network("ok", "p" * 64)))
        self.assertTrue(config.check(config.Network("two\nlines", "longenough")))
        self.assertTrue(config.check(config.Network("ok", "longenough\nwpa-ssid x")))

    def test_save_refuses_invalid_settings(self):
        bad = config.Settings(config.Network("ok", "short"), HOTSPOT)
        with self.assertRaises(ValueError):
            config.save(bad, self.path("config"))
        self.assertFalse(os.path.exists(self.path("config")))


class UplinkTest(TempDirTest):
    def test_render_then_parse(self):
        self.assertEqual(uplink.parse(uplink.render(UPLINK)), UPLINK)

    def test_parses_the_2022_template(self):
        text = ("source-directory /etc/network/interfaces.d\nauto tplink\n"
                "iface tplink inet dhcp\n        wpa-ssid Home\n        wpa-psk  uplink-pass-1")
        self.assertEqual(uplink.parse(text), config.Network("Home", "uplink-pass-1"))

    def test_missing_keys(self):
        self.assertIsNone(uplink.parse("auto lo\niface lo inet loopback\n"))

    def test_install_writes_private_file(self):
        target = self.path("interfaces")
        uplink.install(UPLINK, target)
        self.assertEqual(uplink.current(target), UPLINK)
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)

    def test_current_without_file(self):
        self.assertIsNone(uplink.current(self.path("missing")))


class HotspotTest(TempDirTest):
    def test_render_then_parse(self):
        self.assertEqual(hotspot.parse(hotspot.render(HOTSPOT)), HOTSPOT)

    def test_parses_a_file_with_extra_lines(self):
        text = hotspot.render(HOTSPOT).replace("[wifi]\n", "[wifi]\nseen-bssids=\n")
        self.assertEqual(hotspot.parse(text), HOTSPOT)

    def test_broken_file(self):
        self.assertIsNone(hotspot.parse("not an ini file"))
        self.assertIsNone(hotspot.parse("[wifi]\nssid=x\n"))

    def test_install_writes_private_file(self):
        target = self.path("intel-extender.nmconnection")
        hotspot.install(HOTSPOT, target)
        self.assertEqual(hotspot.current(target), HOTSPOT)
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)


class SyncTest(TempDirTest):
    def test_plan(self):
        self.assertEqual(sync.plan(SETTINGS, UPLINK, HOTSPOT), [])
        self.assertEqual(sync.plan(SETTINGS, None, HOTSPOT), ["uplink"])
        self.assertEqual(sync.plan(SETTINGS, UPLINK, config.Network("old", "old-pass-1")), ["hotspot"])
        self.assertEqual(sync.plan(SETTINGS, None, None), ["uplink", "hotspot"])

    def test_main_rewrites_what_differs_and_reboots_once(self):
        cfg, ifaces, conn = self.path("config"), self.path("interfaces"), self.path("conn")
        config.save(SETTINGS, cfg)
        uplink.install(UPLINK, ifaces)
        hotspot.install(config.Network("old", "old-pass-1"), conn)
        with mock.patch.object(config, "CONFIG_PATH", cfg), \
                mock.patch.object(uplink, "INTERFACES_PATH", ifaces), \
                mock.patch.object(hotspot, "CONNECTION_PATH", conn), \
                mock.patch.object(sync, "reboot") as reboot:
            sync.main([])
            self.assertEqual(hotspot.current(conn), HOTSPOT)
            self.assertEqual(reboot.call_count, 1)

            reboot.reset_mock()
            sync.main([])  # second boot: everything matches
            reboot.assert_not_called()


class WebTest(TempDirTest):
    def setUp(self):
        super().setUp()
        from extender import web
        self.cfg = self.path("config")
        config.save(SETTINGS, self.cfg)
        patcher = mock.patch.object(config, "CONFIG_PATH", self.cfg)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = web.app.test_client()

    def test_index_masks_passwords(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Home Network", page)
        self.assertNotIn("uplink-pass-1", page)

    def test_edit_saves_only_that_network(self):
        response = self.client.post("/edit/hotspot", data={"ssid": "New AP", "password": "new-pass-12"})
        self.assertEqual(response.status_code, 302)
        saved = config.load(self.cfg)
        self.assertEqual(saved.hotspot, config.Network("New AP", "new-pass-12"))
        self.assertEqual(saved.uplink, UPLINK)

    def test_invalid_input_is_refused(self):
        response = self.client.post("/edit/uplink", data={"ssid": "Home", "password": "short"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("8 to 63", response.get_data(as_text=True))
        self.assertEqual(config.load(self.cfg), SETTINGS)

    def test_unknown_network(self):
        self.assertEqual(self.client.get("/edit/other").status_code, 404)


if __name__ == "__main__":
    unittest.main()
