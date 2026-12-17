import unittest
from core import clean, alerts


class Quality(unittest.TestCase):
    def test_invalid(self):
        self.assertEqual(list(clean(["NA", -1, 101, "nan"]).values()), [None]*4)

    def test_threshold(self):
        self.assertEqual(alerts(clean([50, 25, 94, 110])), "")

    def test_alerts(self):
        self.assertEqual(alerts(clean([115, 14, 90, None])), "hr,spo2")

    def test_shape(self):
        with self.assertRaises(ValueError):
            clean([80])
