from pathlib import Path
from typing import List
from cli_parser import CLIParser
from degree import BANDS, Degree
from module import Module
from predictions import forecast
from module_calculator import ModuleCalculator

if __name__ == "__main__":
    parser = CLIParser()
    parser.add_option("target", required=True, value_type=float)
    parser.add_option("load", flag=True, default=True)

    parser.add_command("help", hidden=True)
    parser.add_option("help", command="help", flag=True, hidden=True, default=False)

    parser.add_command("add", description="Add a module")
    parser.add_option("name", command="add", value_type=str, required=True)
    parser.add_option("credits", command="add", required=True, value_type=int)
    parser.add_option("grades", command="add", value_type=List[float])
    parser.add_option("weights", command="add", value_type=List[float])

    parser.add_command("remove", description="Remove a module")
    parser.add_option("name", command="remove", value_type=str, required=True)

    parser.add_command("list", description="List all modules")

    parser.add_command("predict", description="Forecast with MODULE=GRADE entries (predict --help)")
    if parser.args[:1] == ["predict"]:
        parser.set_command()
    else:
        parser.parse()

    if parser.command == "help":
        print(parser)
        raise SystemExit

    year3 = Path("data/year3.csv")
    FILENAME = str(year3) if year3.exists() else "data/scores.csv"
    modules = Module.from_csv(FILENAME)
    predicted = set()
    forecast_target = None
    if parser.command == "predict":
        modules, predicted, forecast_target = forecast(modules, FILENAME, parser.args)
    degree = Degree(Module.from_csv("data/scores.csv"), modules) if year3.exists() else None
    if parser.command in ("list", "predict") and forecast_target is None:
        calculator = ModuleCalculator(modules, target=0)
        if degree:
            if degree.year2 is not None:
                print(f"Year 2: {degree.year2:.2f}% (33.3% of degree)")
            print(f"Year 3: {calculator.total_credits} credits (66.7% of degree)")
        for module in sorted(modules, key=lambda m: m.name):
            label = "[Predicted] " if module.name in predicted else ""
            print(f"{label}{module} | {100 * module.credits / calculator.total_credits:.2f}% of year")
            if module.name in predicted:
                continue
            if any(t.grade is not None for t in module.tests):
                print(f"Grades: {', '.join(map(str, module.tests))}")

        average = calculator.calculate_overall_grade()
        if average is None:
            print("No marks recorded for this year.")
        elif not degree or degree.year2 is None:
            print(f"Total grade: {average:.2f}%")
        else:
            print(f"Year 3 average so far: {average:.2f}%")
            print(f"Projected degree at this average: {degree.mean(average):.1f}%")
        if degree:
            for band in BANDS[:3]:
                print(degree.progress(band))
            print(f"Estimated class: {degree.classification()} (subject to award requirements)")
    else:
        if parser.command == "add":
            inp = parser.get_option("name", command="add")
            match = next(
                (m for m in modules if m.name.lower() == inp.lower()
                 or (year3.exists() and m.name.split()[0].lower() == inp.lower())),
                None,
            )
            if match is not None:
                inp = match.name
                modules.discard(match)
                print(f"Module '{inp}' already exists. Replacing it.")
            try:
                credits = int(parser.get_option("credits", command="add"))
                grades = None
                try:
                    grades = CLIParser.convert_to_list(
                        parser.get_option("grades", command="add"), List[float]
                    )
                    print(grades)

                except TypeError:
                    print("No grade provided, setting to ungraded.")

                weights = None
                if grades is not None:
                    try:
                        weights = CLIParser.convert_to_list(
                            parser.get_option("weights", command="add"), List[float]
                        )
                    except TypeError:
                        print("No weight provided, setting to unweighted.")

                modules.add(Module(inp, credits, grades, weights))
                print(f"Added module: {inp}")
            except TypeError:
                print("Invalid input for --credits. Please enter a number.")
        elif parser.command == "remove":
            inp = parser.get_option("name", command="remove")
            if inp.lower() in {m.name.lower() for m in modules}:
                modules = {m for m in modules if m.name.lower() != inp.lower()}
                print(f"Removed module: {inp}")
            else:
                print(f"Module '{inp}' not found.")

        if (
            parser.command == "add" or parser.command == "remove"
        ) and parser.get_option("load"):
            Module.save_to_csv(modules, FILENAME)

        else:
            target = forecast_target if forecast_target is not None else float(parser.get_option("target"))
            if degree:
                degree.show_target(target)
            else:
                ModuleCalculator(modules, target).calculate()
