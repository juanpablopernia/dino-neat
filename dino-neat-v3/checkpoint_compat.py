"""Compatibility for integer NEAT indexers on Python 3.14."""
import ast
import copyreg
import itertools

def _reduce_count(counter):
    # repr contains the next value without advancing the iterator.
    args = ast.literal_eval("(" + repr(counter)[6:-1] + ",)")
    return itertools.count, args

def register_count_pickle():
    copyreg.pickle(itertools.count, _reduce_count)
