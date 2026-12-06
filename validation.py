
import json
import math
from decimal import Decimal, InvalidOperation
from evidence import validate_evidence_fields

def is_finite_number(value):
    if type(value) not in (int, float):
        return False

    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def is_clean_string(value):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.isprintable()
    )


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")

        result[key] = value

    return result


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")



def parse_decimal(value):
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("Invalid decimal number") from error

    if not number.is_finite():
        raise ValueError("Nonfinite decimal number")

    return number


def normalize_json_numbers(value, path=()):
    if isinstance(value, Decimal):
        is_gate_number = (
            len(path) == 3
            and path[0] == "gates"
            and type(path[1]) is int
            and path[2] in ("value", "limit")
        )

        if is_gate_number:
            return value

        number = float(value)

        if not math.isfinite(number):
            raise ValueError("JSON number exceeds finite range")

        if number == 0 and not value.is_zero():
            raise ValueError("JSON number underflows to zero")

        return number

    if isinstance(value, dict):
        return {
            key: normalize_json_numbers(item, path + (key,))
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            normalize_json_numbers(item, path + (index,))
            for index, item in enumerate(value)
        ]

    return value


def load_json(source):
    result = json.load(
        source,
        object_pairs_hook=reject_duplicate_keys,
        parse_constant=reject_constant,
        parse_float=parse_decimal
    )

    return normalize_json_numbers(result)


def gate_number(value):
    if type(value) is Decimal:
        number = value

    elif type(value) is int:
        number = Decimal(value)

    elif type(value) is float:
        number = Decimal(str(value))

    else:
        raise ValueError("Gate measurement must be numeric")

    if not number.is_finite():
        raise ValueError("Gate measurement must be finite")

    return number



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
        if not is_clean_string(result.get(field)):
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

    validate_evidence_fields(result)


def validate_batch(batch):
    if not isinstance(batch, dict):
        raise ValueError("Batch must be an object")

    if batch.get("phase") not in ["warmup", "measured"]:
        raise ValueError("Invalid batch phase")

    steps = batch.get("steps")

    if (
        type(steps) is not int
        or steps < 0
        or not is_finite_number(steps)
    ):
        raise ValueError("Invalid batch step count")

    elapsed = batch.get("elapsed_ms")

    if not is_finite_number(elapsed) or elapsed <= 0:
        raise ValueError("Invalid batch duration")


def validate_gate(gate):
    if not isinstance(gate, dict):
        raise ValueError("Gate must be an object")

    for field in ["name", "unit"]:
        if not is_clean_string(gate.get(field)):
            raise ValueError(f"Invalid gate field: {field}")

    if gate.get("operator") not in ["<=", ">="]:
        raise ValueError("Unsupported gate operator")

    for field in ["value", "limit"]:
        try:
            gate_number(gate.get(field))
        except ValueError as error:
            raise ValueError(
                f"Invalid gate number: {field}"
            ) from error
