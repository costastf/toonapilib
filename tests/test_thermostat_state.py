import unittest
from unittest.mock import Mock, patch

from toonapilib import InvalidThermostatState, Toon
from toonapilib.toonapilib import THERMOSTAT_STATE_CACHE


class ThermostatStateTests(unittest.TestCase):
    def setUp(self):
        THERMOSTAT_STATE_CACHE.clear()
        self.addCleanup(THERMOSTAT_STATE_CACHE.clear)
        session = patch("toonapilib.toonapilib.Session")
        self.addCleanup(session.stop)
        self.session = session.start().return_value
        self.session.get.return_value.json.return_value = [
            {"agreementId": "test", "displayCommonName": "Test Toon"},
        ]
        self.toon = Toon("dummy-token")

    def serve_presets(self, presets):
        def get(url):
            payload = {"state": presets} if url.endswith("/thermostat/states") else {
                "currentSetpoint": 2000, "activeState": 1, "programState": 1,
            }
            return Mock(status_code=200, json=Mock(return_value=payload))

        self.session.get.side_effect = get

    def test_missing_preset_or_setpoint_does_not_send_update(self):
        for presets in ([], [{"id": 2, "tempValue": None}]):
            with self.subTest(presets=presets):
                THERMOSTAT_STATE_CACHE.clear()
                self.serve_presets(presets)
                with self.assertRaisesRegex(InvalidThermostatState, "Sleep preset"):
                    self.toon.thermostat_state = "Sleep"
                self.session.put.assert_not_called()

    def test_available_preset_uses_its_configured_setpoint(self):
        self.serve_presets([{"id": 2, "tempValue": 1700}])
        self.toon.thermostat_state = "Sleep"
        self.session.put.assert_called_once_with(
            self.toon._api_url + "/thermostat",
            json={"currentSetpoint": 1700, "activeState": 2, "programState": 2},
        )
