from phoenix.failure_classifier import FailureClassifier

classifier = FailureClassifier()

errors = [
    "API timeout",
    "401 Unauthorized",
    "400 Invalid date",
    "503 Service unavailable",
    "500 Internal Server Error",
    "Something unexpected happened"
]

for error in errors:

    print("\nERROR:", error)

    result = classifier.classify(error)

    print("CLASSIFICATION:", result)