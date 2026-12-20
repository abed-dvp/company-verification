from decision_engine import evaluate_company

tests = [
    ("A", 17, "Initial Check Passed"),
    ("A", 0, "Manual Review - Missing management data"),
    ("C", 9, "Manual Review - Company not active"),
    ("UNKNOWN", 17, "Manual Review")
]

passed = 0

for status, managers, expected in tests:
    actual = evaluate_company(status, managers)
    success = actual == expected
    passed += int(success)

    print(status, managers, actual)
    print("PASS" if success else "FAIL")

print(f"Final result: {passed}/{len(tests)}")
