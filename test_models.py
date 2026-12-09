
import unittest

from models import (
    RecyclingSession,
    AutomaticPoint,
    ManualPoint,
    UnknownPoint,
    create_recycling_point
)


class TestRecyclingSession(unittest.TestCase):

    def test_total_packages(self):

        session = RecyclingSession(10, 5, 5)

        self.assertEqual(
            session.total_packages, 20
        )


    def test_xp(self):

        session = RecyclingSession(10, 5, 5)

        self.assertEqual(
            session.calculate_xp(), 200
        )


    def test_deposit(self):

        session = RecyclingSession(10, 5, 5)

        self.assertEqual(
            session.calculate_deposit(), 10.0
        )


    def test_negative_quantity(self):

        with self.assertRaises(ValueError):

            RecyclingSession(-1, 5, 5)


    def test_empty_session(self):

        with self.assertRaises(ValueError):

            RecyclingSession(0, 0, 0)


    def test_maximum_packages(self):

        with self.assertRaises(ValueError):

            RecyclingSession(1001, 0, 0)


    def test_invalid_type(self):

        with self.assertRaises(ValueError):

            RecyclingSession("10", 5, 5)


class TestRecyclingPoint(unittest.TestCase):

    def test_automatic_point(self):

        point = create_recycling_point({

            "name": "Kaufland",

            "return_type": "RVM"

        })

        self.assertIsInstance(
            point, AutomaticPoint
        )

        self.assertEqual(
            point.get_return_label(),
            "Automatic (RVM)"
        )


    def test_manual_point(self):

        point = create_recycling_point({

            "name": "Local Store",

            "return_type": "MANUAL"

        })

        self.assertIsInstance(
            point, ManualPoint
        )

        self.assertEqual(
            point.get_return_label(),
            "Manual Return"
        )


    def test_unknown_point(self):

        point = create_recycling_point({

            "name": "Test Station",

            "return_type": "NONE"

        })

        self.assertIsInstance(
            point, UnknownPoint
        )

        self.assertEqual(
            point.get_return_label(),
            "Unconfirmed Type"
        )


if __name__ == "__main__":

    unittest.main()
