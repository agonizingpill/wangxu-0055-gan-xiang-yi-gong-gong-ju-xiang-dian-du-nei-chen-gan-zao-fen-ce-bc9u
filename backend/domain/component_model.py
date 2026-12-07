"""Separate mixed sensors and identify the dominant internal-moisture component."""
import numpy as np
from sklearn.decomposition import FastICA
from sklearn.linear_model import LinearRegression

from core.errors import DomainError
from domain.drying_references import checksum
from domain.sensor_packets import SIGNALS

REFS = ("surface_reference_g", "core_reference_g", "ambient_reference")
MAX_MODELED_CORE_G = 1.2
MIN_COMPONENT_CORRELATION = .68


def matrix(rows, keys):
    return np.asarray([[float(row[key]) for key in keys] for row in rows])


def _reference_fit(reference, measured):
    if len(reference) < 30 or len({row["run"] for row in reference}) < 2:
        raise DomainError(409, "Separation needs two same-material witness runs and 30 labeled points")
    signals, targets = matrix(reference, SIGNALS), matrix(reference, REFS)
    if np.linalg.matrix_rank(signals - signals.mean(axis=0)) != 3:
        raise DomainError(409, "Drier reference does not distinguish three directions")
    if np.std(targets[:, 1]) < .05 or np.std(targets[:, 0]) < .05:
        raise DomainError(409, "Drier reference does not distinguish surface and core moisture")
    ica = FastICA(n_components=3, whiten="unit-variance", random_state=22, max_iter=1000, tol=.0001)
    components = ica.fit_transform(signals)
    sample_components = ica.transform(matrix(measured, SIGNALS))
    return ica, components, sample_components, targets


def total_residual_curve(reference, measured):
    """Estimate the combined surface and core residual water at both ends of one curve."""
    ica, components, sample_components, targets = _reference_fit(reference, measured)
    correlations = np.corrcoef(components.T, targets[:, :2].T)[:3, 3:]
    surface_component = int(np.argmax(np.abs(correlations[:, 0])))
    core_component = int(np.argmax(np.abs(correlations[:, 1])))
    surface_correlation = float(correlations[surface_component, 0])
    core_correlation = float(correlations[core_component, 1])
    if abs(surface_correlation) < MIN_COMPONENT_CORRELATION or abs(core_correlation) < MIN_COMPONENT_CORRELATION:
        raise DomainError(409, "No independent sensor component is identified as surface or core moisture")
    if surface_component == core_component:
        raise DomainError(409, "Surface and core moisture collapse onto one sensor component")
    scale = LinearRegression().fit(components, targets[:, :2])
    layers = np.maximum(0.0, scale.predict(sample_components))
    total = layers[:, 0] + layers[:, 1]
    head = float(np.mean(total[:3]))
    tail = float(np.mean(total[-3:]))
    return {
        "method": "fastica_total_residual_projection", "reference_points": len(reference),
        "reference_sha256": checksum(reference), "mixing_matrix": ica.mixing_.round(6).tolist(),
        "surface_component": surface_component, "core_component": core_component,
        "surface_reference_correlation": round(surface_correlation, 6),
        "core_reference_correlation": round(core_correlation, 6),
        "head_total_g": round(head, 5), "tail_total_g": round(tail, 5),
        "tail_peak_total_g": round(float(np.max(total[-3:])), 5),
        "removed_total_g": round(head - tail, 5),
    }


def independent_core(reference, measured):
    if len(reference) < 30 or len({row["run"] for row in reference}) < 2:
        raise DomainError(409, "Separation needs two same-material witness runs and 30 labeled points")
    signals, targets = matrix(reference, SIGNALS), matrix(reference, REFS)
    if np.linalg.matrix_rank(signals - signals.mean(axis=0)) != 3 or np.std(targets[:, 1]) < .05:
        raise DomainError(409, "Drier reference does not distinguish three directions and core moisture")
    ica = FastICA(n_components=3, whiten="unit-variance", random_state=22, max_iter=1000, tol=.0001)
    components = ica.fit_transform(signals)
    correlation = np.corrcoef(components.T, targets[:, 1])[:-1, -1]
    core = int(np.argmax(np.abs(correlation)))
    if abs(correlation[core]) < .68:
        raise DomainError(409, "No independent sensor component is identified as core moisture")
    scale = LinearRegression().fit(components[:, [core]], targets[:, 1])
    sample_components = ica.transform(matrix(measured, SIGNALS))
    estimates = np.maximum(0.0, scale.predict(sample_components[:, [core]]))
    tail = float(np.max(estimates[-3:]))
    return {
        "method": "fastica_core_projection", "reference_points": len(reference), "reference_sha256": checksum(reference),
        "mixing_matrix": ica.mixing_.round(6).tolist(), "core_component": core,
        "core_reference_correlation": round(float(correlation[core]), 6),
        "core_curve_g": estimates.round(5).tolist(), "maximum_tail_core_g": round(tail, 5),
        "decision": "dry" if tail <= MAX_MODELED_CORE_G else "hold",
    }
