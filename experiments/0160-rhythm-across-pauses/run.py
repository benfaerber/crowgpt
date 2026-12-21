"""Can the next run's opening pace be anticipated from the previous run?"""

from order import run
from sequences import HERE, groups, load

if __name__ == "__main__":
    run(HERE, groups(load()), False)
