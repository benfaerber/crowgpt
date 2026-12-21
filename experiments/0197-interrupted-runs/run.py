import sys

from catalog import HERE, rows
from turns import analysis, save

if __name__ == "__main__":
    part = sys.argv[1]
    data = rows(int(part[-1]), part.startswith("other"))
    out = analysis(data, part)
    save(HERE / (part + ".json"), out)
