from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import isclose

from module_calculator import ModuleCalculator


# Sheffield General Regulations for First Degrees, paragraphs 59–61.
# https://sheffield.ac.uk/media/20131/download#page=38
@dataclass(frozen=True)
class Band:
    name: str
    threshold: float
    borderline: float


BANDS = (
    Band("First", 69.5, 68.0),
    Band("2:1", 59.5, 58.0),
    Band("2:2", 49.5, 48.0),
    Band("Third", 44.5, 43.5),
    Band("Pass", 39.5, 38.0),
)


def complete(module):
    return module.is_complete() and isclose(sum(t.weight for t in module.tests), 1)


class Degree:
    def __init__(self, previous, current):
        self.previous = ModuleCalculator(previous, 0)
        self.current = ModuleCalculator(current, 0)
        self.modules = [*previous, *current]
        self.year2 = self.previous.calculate_overall_grade()
        self.required = (self.previous.total_credits + self.current.total_credits) / 2

    def mean(self, year3):
        weighted = 0.333 * self.year2 + 0.667 * year3
        return float(Decimal(str(round(weighted, 10))).quantize(Decimal("0.1"), ROUND_HALF_UP))

    def qualifying(self, band):
        return sum(
            m.credits for m in self.modules
            if complete(m) and m.calculate_overall_grade() >= band.threshold - 1e-9
        )

    def progress(self, band):
        earned = self.qualifying(band)
        needed = max(0, self.required - earned)
        available = sum(m.credits for m in self.modules if not complete(m))
        if needed > available:
            status = "credit requirement unreachable"
        elif needed:
            status = f"{needed:g} more credits needed"
        else:
            status = "credit requirement met"
        return (f"{band.name} borderline ({band.borderline:.1f}% overall): "
                f"{earned}/{self.required:g} credits at {band.threshold:.1f}% or above, {status}")

    def classification(self):
        if not self.previous.modules or not self.current.modules or not all(complete(m) for m in self.modules):
            return "pending"
        mean = self.mean(self.current.calculate_overall_grade())
        for band in BANDS:
            if mean >= band.threshold:
                return band.name
            if mean >= band.borderline and self.qualifying(band) >= self.required:
                return f"{band.name} (borderline uplift)"
        return "below classification thresholds"

    def show_target(self, target):
        if not self.previous.modules or not all(complete(m) for m in self.previous.modules):
            print("Complete Year 2 marks before calculating a degree target.")
            return
        points, credits = self.current.graded_totals()
        remaining = self.current.total_credits - credits
        if remaining <= 1e-9:
            print(f"No credits remaining. Estimated class: {self.classification()}")
            return

        def route(label, goal):
            year3 = (goal - 0.333 * self.year2) / 0.667
            required = (year3 * self.current.total_credits - points) / remaining
            result = f"{max(0, required):.2f}%" if required <= 100 else "unreachable"
            print(f"{label} ({goal:g}% overall) — remaining work: {result}")

        print("Average targets before rounding the degree mean:")
        route("Exact target", target)
        for band in BANDS:
            if target in (band.threshold + 0.5, band.threshold, band.borderline):
                if target != band.threshold:
                    route(f"{band.name} standard", band.threshold)
                if target != band.borderline:
                    route(f"{band.name} borderline", band.borderline)
                print(self.progress(band))
                break
