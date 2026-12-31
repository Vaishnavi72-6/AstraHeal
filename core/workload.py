from core.task import Task, Criticality


def spacecraft_workload():
    return [
        Task(
            "Attitude Control",
            Criticality.CRITICAL,
            20, 4, 20
        ),
        Task(
            "Power Management",
            Criticality.CRITICAL,
            50, 5, 50
        ),
        Task(
            "Thermal Control",
            Criticality.HIGH,
            100, 8, 100
        ),
        Task(
            "Communication",
            Criticality.HIGH,
            100, 10, 100
        ),
        Task(
            "Payload Processing",
            Criticality.MEDIUM,
            200, 30, 200
        ),
        Task(
            "Diagnostic Logging",
            Criticality.LOW,
            500, 10, 500
        )
    ]
