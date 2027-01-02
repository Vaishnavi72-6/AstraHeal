import pytest

from adaptive_engine.observation_risk import (
    ObservationRiskEstimator,
    detection_probability
)


def test_zero_fault_probability():
    for mode in ("NONE", "DMR", "TMR"):
        assert detection_probability(0, mode) == 0


def test_detection_probability():
    assert detection_probability(
        0.1, "DMR"
    ) == pytest.approx(0.1896875)

    assert detection_probability(
        0.1, "TMR"
    ) == pytest.approx(0.2709990234375)


def test_unprotected_execution():
    risk = ObservationRiskEstimator()

    before = risk.summary("ADCS")

    risk.update("ADCS", "NONE", 1000, 0)

    assert risk.summary("ADCS") == before


def test_dmr_estimation():
    risk = ObservationRiskEstimator()

    risk.update("ADCS", "DMR", 10000, 1897)

    assert abs(risk.estimate("ADCS") - 0.1) < 0.01


def test_tmr_estimation():
    risk = ObservationRiskEstimator()

    risk.update("ADCS", "TMR", 10000, 2710)

    assert abs(risk.estimate("ADCS") - 0.1) < 0.01


def test_posterior_normalization():
    risk = ObservationRiskEstimator()

    risk.update("ADCS", "DMR", 1000, 190)

    assert sum(
        risk.posterior("ADCS")
    ) == pytest.approx(1.0)


def test_uncertainty_bound():
    risk = ObservationRiskEstimator()

    risk.update("ADCS", "DMR", 1000, 190)

    assert risk.upper_bound("ADCS") >= risk.estimate("ADCS")


def test_task_independence():
    risk = ObservationRiskEstimator()

    before = risk.summary("PAYLOAD")

    risk.update("ADCS", "DMR", 1000, 190)

    assert risk.summary("PAYLOAD") == before


def test_invalid_observations():
    risk = ObservationRiskEstimator()

    with pytest.raises(ValueError):
        risk.update("ADCS", "DMR", 10, 11)

    with pytest.raises(ValueError):
        risk.update("ADCS", "TMR", 10, -1)

    with pytest.raises(ValueError):
        risk.update("ADCS", "NONE", 10, 1)

    with pytest.raises(ValueError):
        risk.update("ADCS", "CHECKPOINT", 10, 1)


def test_risk_weight_range():
    risk = ObservationRiskEstimator()

    risk.update("ADCS", "TMR", 1000, 500)

    assert 1 <= risk.weight("ADCS") <= 10
