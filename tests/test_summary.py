import math
import unittest

from core.protocol import MI, decode_message


def summary(version, status, extended=0x8000):
    payload = bytearray(71)
    payload[1:5] = bytes([0xe4, 0x07, 1, 1])  # 2020-01-01
    payload[9] = version
    payload[12:14] = (150).to_bytes(2, 'little')
    offset = 56 if version == 2 else 32
    payload[offset:offset+2] = status.to_bytes(2, 'little')
    if version == 2:
        payload[69:71] = extended.to_bytes(2, 'little')
    return decode_message(MI.SummaryDataPacket, bytes(payload))


class SummaryStatusTest(unittest.TestCase):
    def test_missing_status_preserves_channels_and_readings(self):
        for version in (2, 3):
            with self.subTest(version=version):
                valid = summary(version, 0x0021)
                missing = summary(version, 0)
                self.assertEqual(list(missing.as_dict()), list(valid.as_dict()))
                self.assertEqual(missing.respiration_rate, 15)
                self.assertTrue(math.isnan(missing.device_worn_confidence))
                self.assertTrue(math.isnan(missing.respiration_rate_unreliable))
                self.assertTrue(math.isnan(missing.external_sensors_connected))
                self.assertAlmostEqual(valid.device_worn_confidence, 2/3)
                self.assertIs(valid.respiration_rate_unreliable, True)
                self.assertIs(valid.external_sensors_connected, False)

    def test_missing_or_invalid_extended_flags(self):
        for word in (0xffff, 0, 0x7fff):
            with self.subTest(word=word):
                msg = summary(2, 0x0001, word)
                self.assertTrue(math.isnan(msg.resp_rate_low))
                self.assertTrue(math.isnan(msg.resp_rate_high))
                self.assertTrue(math.isnan(msg.br_amplitude_low))
                self.assertTrue(math.isnan(msg.br_amplitude_high))
                self.assertTrue(math.isnan(msg.br_amplitude_variance_high))
                self.assertTrue(math.isnan(msg.br_signal_eval_state))

    def test_extended_flags_survive_missing_main_status(self):
        msg = summary(2, 0, 0x8045)
        self.assertIs(msg.resp_rate_low, True)
        self.assertIs(msg.resp_rate_high, False)
        self.assertIs(msg.br_amplitude_low, True)
        self.assertEqual(msg.br_signal_eval_state, 2)
