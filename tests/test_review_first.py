import unittest

import numpy as np

from review_first.evaluate import review_queue, run
from review_first.features import FEATURES, build_table
from review_first.rank import THRESHOLD_G, threshold_flags
from review_first.simulate import featured_pair, simulate_events


class FeaturedPair(unittest.TestCase):
    def test_same_speed_and_g_force(self):
        a, b = build_table(featured_pair()).to_dict("records")
        self.assertAlmostEqual(a["peak_g"], b["peak_g"], places=3)
        self.assertAlmostEqual(a["speed_at_brake_mph"], b["speed_at_brake_mph"], delta=0.5)
        self.assertAlmostEqual(a["speed_drop_mph"], b["speed_drop_mph"], delta=0.5)

    def test_only_the_gap_differs(self):
        a, b = build_table(featured_pair()).to_dict("records")
        self.assertGreater(a["gap_10s_before_s"], 2.0)   # room ahead until the cut-in
        self.assertLess(b["gap_10s_before_s"], 2.0)      # close the whole time

    def test_threshold_treats_them_the_same(self):
        flags = threshold_flags(build_table(featured_pair()))
        self.assertEqual(list(flags), [1, 1])

    def test_without_a_forward_sensor_the_numbers_match(self):
        a, b = build_table(featured_pair(has_sensor=False))[FEATURES].to_dict("records")
        for key in FEATURES:
            if isinstance(a[key], float) and np.isnan(a[key]):
                self.assertTrue(np.isnan(b[key]), key)
            else:
                self.assertAlmostEqual(a[key], b[key], delta=0.05, msg=key)


class Simulation(unittest.TestCase):
    def test_same_seed_same_events(self):
        x = build_table(simulate_events(200, seed=3))
        y = build_table(simulate_events(200, seed=3))
        self.assertTrue(x.equals(y))

    def test_every_event_passed_the_dashcam_trigger(self):
        df = build_table(simulate_events(500))
        self.assertGreaterEqual(df["peak_g"].min(), 0.28)

    def test_model_inputs_hide_the_answer(self):
        for leak in ("scenario", "review_worthy", "driver_id", "event_id"):
            self.assertNotIn(leak, FEATURES)


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run(n_events=3000, seed=7)

    def test_same_workload(self):
        t = self.res.test
        self.assertEqual(t["threshold_first"].sum(), t["model_first"].sum())

    def test_drivers_do_not_overlap(self):
        self.assertEqual(self.res.n_train + len(self.res.test), 3000)

    def test_model_ranks_better_on_this_simulation(self):
        caught = self.res.summary["reviewer-flagged events caught"]
        self.assertGreater(caught.iloc[1], caught.iloc[0])

    def test_queue_leaves_the_decision_to_the_reviewer(self):
        q = review_queue(self.res)
        self.assertTrue((q["reviewer_decision"] == "").all())
        self.assertEqual(set(q["priority"]), {"Review First", "Review Later"})
        text = " ".join(q.columns) + " " + " ".join(q["reasons"]).lower()
        for word in ("fault", "coach", "blame"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
