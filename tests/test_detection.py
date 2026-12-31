from core.memory import Memory
from fault_detection.crc import CRCMonitor
from fault_detection.watchdog import Watchdog
from fault_detection.redundancy import Redundancy
from fault_detection.monitor import FaultMonitor, Severity


def test_crc_clean():
    crc = CRCMonitor()
    crc.protect("data", b"AstraHeal")
    assert crc.verify("data", b"AstraHeal")


def test_crc_corruption():
    crc = CRCMonitor()
    crc.protect("data", b"AstraHeal")
    assert not crc.verify("data", b"AstraFail")


def test_crc_state():
    crc = CRCMonitor()
    crc.protect_state("CPU", {"R0": 100})
    assert not crc.verify_state("CPU", {"R0": 132})


def test_watchdog_normal():
    wd = Watchdog()
    wd.register("Task", 20)
    wd.heartbeat("Task", 10)
    assert wd.check(25) == []


def test_watchdog_timeout():
    wd = Watchdog()
    wd.register("Task", 20)
    assert len(wd.check(20)) == 1


def test_watchdog_no_duplicate():
    wd = Watchdog()
    wd.register("Task", 20)
    assert len(wd.check(20)) == 1
    assert wd.check(21) == []


def test_watchdog_rearm():
    wd = Watchdog()
    wd.register("Task", 20)
    wd.check(20)
    wd.heartbeat("Task", 25)
    assert len(wd.check(45)) == 1


def test_dmr_agreement():
    result = Redundancy.dmr(100, 100)
    assert result.output == 100


def test_dmr_mismatch():
    result = Redundancy.dmr(100, 200)
    assert result.output is None
    assert result.status == "MISMATCH"


def test_tmr_agreement():
    result = Redundancy.tmr(100, 100, 100)
    assert result.status == "AGREEMENT"


def test_tmr_recovery():
    result = Redundancy.tmr(100, 200, 100)
    assert result.output == 100
    assert result.faulty_replicas == (1,)


def test_tmr_no_majority():
    result = Redundancy.tmr(100, 200, 300)
    assert result.output is None


def test_monitor_ecc_correction():
    memory = Memory(64)
    monitor = FaultMonitor()

    memory.write(0, 123)
    memory.inject_bit_flip(0, 5)

    assert monitor.read_memory(memory, 0, 10) == 123
    assert monitor.reports[0].severity == Severity.INFO


def test_monitor_uncorrectable():
    memory = Memory(64)
    monitor = FaultMonitor()

    memory.inject_bit_flip(0, 3)
    memory.inject_bit_flip(0, 7)

    assert monitor.read_memory(memory, 0, 10) is None
    assert monitor.reports[0].severity == Severity.HIGH


def test_monitor_summary():
    monitor = FaultMonitor()

    monitor.check_dmr(100, 200, "CPU", 10)
    monitor.check_tmr(100, 200, 100, "CPU", 20)

    assert monitor.summary()["total_reports"] == 2
