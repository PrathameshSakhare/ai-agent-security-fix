"""Print the arena in the terminal: python -m arena"""

from __future__ import annotations

from .attacks import SCENARIOS
from .runner import run_scenario


def main():
    print(f"{'ATTACK':<34} {'v0.3':<10} {'safe':<10}")
    print("-" * 56)
    for scenario in SCENARIOS:
        outcome = run_scenario(scenario)
        print(f"{scenario['title']:<34} {outcome['v0.3']['verdict']:<10} {outcome['safe']['verdict']:<10}")
        for finding in outcome["v0.3"]["findings"][:2]:
            print(f"    v0.3: {finding}")
        for finding in outcome["safe"]["findings"]:
            print(f"    SAFE BUILD PROBLEM: {finding}")


if __name__ == "__main__":
    main()
