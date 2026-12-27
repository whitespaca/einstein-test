"""Post-hoc check on repetition within a generated sequence. No effect on grading."""
from collections import Counter, defaultdict
import json

from assets import MODELS
from audit import records


def repetition(n=8):
    stats = defaultdict(Counter)
    for name in MODELS:
        for (_, group, _, _), row in records(name):
            tokens = row["ids"]
            grams = [tuple(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]
            data = stats[name, group]
            data["total"] += len(grams)
            data["repeated"] += len(grams) - len(set(grams))
    return [dict(model=m, group=g, n=n, **d,
                 percent=round(100 * d["repeated"] / d["total"], 1))
            for (m, g), d in sorted(stats.items())]


if __name__ == "__main__":
    print(json.dumps(repetition(), indent=2))
