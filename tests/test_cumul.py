"""Two-summer confirmation of the cumulative mined footprint (amendment 1.0.4)."""
import unittest

import numpy as np

from nasa_in_mining.mining.cumul import confirmed_opening, first_detection_last_summer


def series(*years_of_classes):
    """One pixel per column; each argument is the row of classes for one summer (0 = not observed)."""
    classes = {2015 + i: np.array([row], "uint8") for i, row in enumerate(years_of_classes)}
    observed = {y: c > 0 for y, c in classes.items()}
    return classes, observed


class ConfirmedOpening(unittest.TestCase):
    def test_rules(self):
        classes, observed = series(
            # px0 mined from the start | px1 single-summer error | px2 opened in 2016 | px3 cloud in 2017 | px4 only in the last summer
            [3, 1, 1, 1, 1],
            [3, 3, 2, 1, 1],
            [2, 1, 3, 0, 1],
            [3, 1, 3, 3, 3],
        )
        opening = confirmed_opening(classes, observed)[0]
        # px0: 2015 confirmed by 2016; px1: never confirmed; px2: 2016 confirmed by 2017;
        # px3: mined in 2017 is not observed, so the 2018 detection is the last summer and stays unconfirmed
        self.assertEqual(opening.tolist(), [2015, 0, 2016, 0, 0])
        pending = first_detection_last_summer(classes, observed)[0]
        self.assertEqual(pending.tolist(), [False, False, False, True, True])

    def test_next_observed_summer_confirms(self):
        classes, observed = series([1], [3], [0], [2], [1])
        self.assertEqual(confirmed_opening(classes, observed)[0].tolist(), [2016])

    def test_flicker_after_gap_is_not_confirmed(self):
        classes, observed = series([1], [3], [0], [1], [1])
        self.assertEqual(confirmed_opening(classes, observed)[0].tolist(), [0])


if __name__ == "__main__":
    unittest.main()
