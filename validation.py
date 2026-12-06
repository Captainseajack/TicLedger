
import math


def is_finite_number(value):
    if type(value) not in (int, float):
        return False

    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_result(result):
    if not isinstance(result, dict):
        raise ValueError("Result must be a JSON object")

    if type(result.get("schema")) is not int or result["schema"] != 1:
        raise ValueError("Unsupported schema version")

    required_strings = [
        "run_id",
        "recipe",
        "comparison_key",
        "treatment",
        "execution",
        "evidence"
    ]

    for field in required_strings:
        value = result.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing or invalid field: {field}")

    valid_execution = [
        "completed",
        "refused",
        "intervened",
        "failed",
        "interrupted"
    ]

    if result["execution"] not in valid_execution:
        raise ValueError("Invalid execution status")

    if result["evidence"] not in ["complete", "partial"]:
        raise ValueError("Invalid evidence status")

    for field in ["batches", "render_frame_ms", "gates"]:
        if field in result and not isinstance(result[field], list):
            raise ValueError(f"{field} must be an array")

    for batch in result.get("batches", []):
        validate_batch(batch)

    for frame in result.get("render_frame_ms", []):
        if not is_finite_number(frame) or frame <= 0:
            raise ValueError("Invalid frame duration")

    for gate in result.get("gates", []):
        validate_gate(gate)


def validate_batch(batch):
    if not isinstance(batch, dict):
        raise ValueError("Batch must be an object")

    if batch.get("phase") not in ["warmup", "measured"]:
        raise ValueError("Invalid batch phase")

    steps = batch.get("steps")

    if type(steps) is not int or steps < 0:
        raise ValueError("Invalid batch step count")

    elapsed = batch.get("elapsed_ms")

    if not is_finite_number(elapsed) or elapsed <= 0:
        raise ValueError("Invalid batch duration")


def validate_gate(gate):
    if not isinstance(gate, dict):
        raise ValueError("Gate must be an object")

    for field in ["name", "unit"]:
        value = gate.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid gate field: {field}")

    if gate.get("operator") not in ["<=", ">="]:
        raise ValueError("Unsupported gate operator")

    for field in ["value", "limit"]:
        if not is_finite_number(gate.get(field)):
            raise ValueError(f"Invalid gate number: {field}")
