import zen
from pathlib import Path


def evaluate_company(status, managers):
    try:
        path = Path(__file__).with_name("KYB-simulation.json")

        engine = zen.ZenEngine()
        decision = engine.create_decision(
            path.read_text(encoding="utf-8-sig")
        )

        result = decision.evaluate({
            "status": status,
            "managers": managers
        })

        return result["result"]["decision"]

    except Exception as error:
        print("Decision Engine Error:", error)
        return "Manual Review - Decision Engine Error"
