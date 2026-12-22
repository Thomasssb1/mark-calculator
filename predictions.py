import argparse
import json
from pathlib import Path

from degree import complete
from module import Module


def forecast(modules, filename, args):
    parser = argparse.ArgumentParser(prog="mark-calculator predict", allow_abbrev=False)
    parser.add_argument("marks", nargs="*", metavar="MODULE=GRADE")
    parser.add_argument("--target", type=float, help="Calculate the remaining average")
    clear = parser.add_mutually_exclusive_group()
    clear.add_argument("--clear", metavar="MODULE")
    clear.add_argument("--clear-all", action="store_true")
    options = parser.parse_args(args)
    if options.marks and (options.clear is not None or options.clear_all):
        parser.error("Set or clear predictions in separate commands.")

    path = Path(filename).with_suffix(".predictions.json")
    saved = json.loads(path.read_text()) if path.exists() else {}

    def resolve(key, names):
        key = key.strip().casefold()
        matches = [n for n in names if n.casefold() == key]
        if not matches:
            matches = [n for n in names if n.split()[0].casefold() == key]
        if len(matches) != 1:
            parser.error(f"Unknown or ambiguous module '{key}'. Use the full name.")
        return matches[0]

    by_name = {m.name: m for m in modules}
    if options.clear_all:
        saved.clear()
    elif options.clear is not None:
        del saved[resolve(options.clear, saved)]
    for entry in options.marks:
        key, _, value = entry.rpartition("=")
        name = resolve(key, by_name)
        module = by_name[name]
        if complete(module):
            parser.error(f"{name} already has a final mark.")
        try:
            grade = float(value)
        except ValueError:
            parser.error("Enter a mark as MODULE=GRADE.")
        if not 0 <= grade <= 100:
            parser.error("Predicted marks must be between 0 and 100.")
        if not possible(module, grade):
            parser.error(f"{grade:g}% is impossible with the marks recorded for {name}.")
        saved[name] = grade

    if options.marks or options.clear is not None or options.clear_all:
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(saved, indent=2) + "\n")
        temp.replace(path)

    print("Forecast only. Actual marks are unchanged.")
    projected = set()
    predicted = set()
    for module in modules:
        grade = saved.get(module.name)
        if grade is None or complete(module):
            projected.add(module)
        elif possible(module, grade):
            predicted.add(module.name)
            projected.add(Module(module.name, module.credits, [grade]))
        else:
            print(f"Ignoring outdated prediction for {module.name}.")
            projected.add(module)
    if not predicted:
        print("No active predictions.")
    for name in sorted(predicted):
        print(f"Predicted: {name} {saved[name]:g}%")
    return projected, predicted, options.target


def possible(module, grade):
    earned = module.calculate_overall_grade()
    remaining = 1 - sum(t.weight for t in module.tests if not t.is_incomplete())
    return earned - 1e-9 <= grade <= earned + remaining * 100 + 1e-9
