
def validate_evidence_fields(result):
    if "reason" in result:
        reason = result["reason"]

        if (
            not isinstance(reason, str)
            or not reason.strip()
            or not reason.isprintable()
        ):
            raise ValueError("Invalid outcome reason")

    artifacts = result.get("artifacts", [])

    if not isinstance(artifacts, list):
        raise ValueError("Artifacts must be an array")

    for artifact in artifacts:
        if not isinstance(artifact, dict):
            raise ValueError("Artifact must be an object")

        kind = artifact.get("kind")

        if (
            not isinstance(kind, str)
            or not kind.strip()
            or not kind.isprintable()
        ):
            raise ValueError("Invalid artifact kind")

        validate_artifact_path(artifact.get("path"))


def validate_artifact_path(path):
    if (
        not isinstance(path, str)
        or not path.strip()
        or not path.isprintable()
    ):
        raise ValueError("Invalid artifact path")

    if any(character in path for character in '\\:<>"|?*'):
        raise ValueError("Artifact path contains prohibited characters")

    parts = path.split("/")

    for part in parts:
        if part in ("", ".", ".."):
            raise ValueError("Artifact path must be relative and contained")

        if part.endswith((".", " ")):
            raise ValueError("Invalid artifact path component")


def resolve_artifacts(artifacts, record_directory, root):
    references = []

    for artifact in artifacts:
        validate_artifact_path(artifact["path"])

        target = (
            record_directory / artifact["path"]
        ).resolve()

        if not target.is_relative_to(root):
            raise ValueError("Artifact is outside the results directory")

        available = target.is_file()

        if target.exists() and not available:
            raise ValueError("Artifact is not a regular file")

        references.append({
            "kind": artifact["kind"],
            "path": target.relative_to(root).as_posix(),
            "available": available
        })

    return references
