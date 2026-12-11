"""Measure the rule-based NLU on a labelled set of user messages.

Usage: python scripts/nlu_eval.py [path]   (default tests/data/nlu_eval.jsonl)

Reports intent accuracy, per-intent precision and recall, and slot accuracy
(a slot counts as correct only when its value matches exactly). Each message
is read as the first turn of a conversation, with no pending request.
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.chat.nlu import detect_intent, extract_slots  # noqa: E402

DEFAULT = Path(__file__).resolve().parents[1] / "tests" / "data" / "nlu_eval.jsonl"


def load(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def evaluate(examples):
    """Return a dict of metrics and the list of mistakes."""
    tp, fp, fn = Counter(), Counter(), Counter()
    slot_total = slot_ok = 0
    mistakes = []
    for ex in examples:
        predicted = detect_intent(ex["text"], {})
        expected = ex["intent"]
        if predicted == expected:
            tp[expected] += 1
        else:
            fp[predicted] += 1
            fn[expected] += 1
            mistakes.append(f"intent  {ex['text']!r}: expected {expected}, got {predicted}")
        slots = extract_slots(ex["text"])
        for name, value in ex.get("slots", {}).items():
            slot_total += 1
            if slots.get(name) == value:
                slot_ok += 1
            else:
                mistakes.append(f"slot    {ex['text']!r}: {name} expected {value!r}, got {slots.get(name)!r}")
    per_intent = {}
    for intent in sorted(set(tp) | set(fn)):
        precision = tp[intent] / (tp[intent] + fp[intent]) if tp[intent] + fp[intent] else 0.0
        recall = tp[intent] / (tp[intent] + fn[intent]) if tp[intent] + fn[intent] else 0.0
        per_intent[intent] = (precision, recall, tp[intent] + fn[intent])
    return {
        "examples": len(examples),
        "intent_accuracy": sum(tp.values()) / len(examples),
        "slot_accuracy": slot_ok / slot_total if slot_total else 1.0,
        "slots": slot_total,
        "per_intent": per_intent,
    }, mistakes


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    metrics, mistakes = evaluate(load(path))
    print(f"Messages: {metrics['examples']}")
    print(f"Intent accuracy: {metrics['intent_accuracy']:.1%}")
    print(f"Slot accuracy: {metrics['slot_accuracy']:.1%} ({metrics['slots']} labelled slots)")
    print(f"{'intent':<18}{'precision':>10}{'recall':>8}{'n':>5}")
    for intent, (precision, recall, n) in metrics["per_intent"].items():
        print(f"{intent:<18}{precision:>10.2f}{recall:>8.2f}{n:>5}")
    if mistakes:
        print("\nMistakes:")
        print("\n".join(mistakes))


if __name__ == "__main__":
    main()
