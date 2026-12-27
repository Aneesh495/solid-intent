"""Closed-form word model for family suggestions. No inferred dimensions."""

from collections import Counter
from importlib.resources import files
from math import log
import json
import re


def words(phrase):
    return re.findall("[a-z]+", phrase.lower())


def corpus():
    return json.loads(files("solid").joinpath("data", "phrases.json").read_bytes())


def fit(samples):
    counts = {
        label: Counter(word for phrase in phrases for word in words(phrase))
        for label, phrases in samples.items()
    }
    vocabulary = set().union(*counts.values())
    total = sum(map(len, samples.values()))
    weights = {}
    for label, matches in counts.items():
        denominator = matches.total() + len(vocabulary)
        weights[label] = (
            log(len(samples[label]) / total),
            {word: log((matches[word] + 1) / denominator) for word in sorted(vocabulary)},
        )
    return weights


def suggest(phrase, model):
    tokens = words(phrase)
    scores = {
        name: prior + sum(weights.get(w, 0) for w in tokens)
        for name, (prior, weights) in model.items()
    }
    first, second = sorted(scores, key=scores.get, reverse=True)[:2]
    return first if scores[first] - scores[second] >= log(1.5) else None


def evaluate_model():
    from .intent import ALIASES

    data = corpus()
    model = fit(data["train"])
    rows = []
    for label, phrases in data["test"].items():
        for phrase in phrases:
            prediction = suggest(phrase, model)
            baseline = next(
                (name for alias, name in ALIASES.items() if alias in words(phrase)), None
            )
            rows.append(
                {"phrase": phrase, "label": label, "model": prediction, "baseline": baseline}
            )
    stats = {
        key: {
            "correct": sum(row[key] == row["label"] for row in rows),
            "abstained": sum(row[key] is None for row in rows),
        }
        for key in ("baseline", "model")
    }
    return {
        "method": "multinomial naive Bayes, additive smoothing 1, odds threshold 1.5",
        "optimizer_steps": 0,
        "train": sum(map(len, data["train"].values())),
        "test": len(rows),
        "results": stats,
        "rows": rows,
    }
