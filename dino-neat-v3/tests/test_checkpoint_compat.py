import itertools
import pickle
import unittest
from checkpoint_compat import register_count_pickle

class CounterSerialization(unittest.TestCase):
    def test_round_trip_keeps_counter_position(self):
        register_count_pickle()
        for counter in (itertools.count(101), itertools.count(400, 3)):
            next(counter)
            position = repr(counter)
            restored = pickle.loads(pickle.dumps(counter))
            self.assertEqual(repr(counter), position)
            self.assertEqual([next(counter) for _ in range(4)],
                             [next(restored) for _ in range(4)])
