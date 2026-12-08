"""Explicit developer-owned SDK registration; no project-controlled import or pickle input."""
import inspect
import pickle
def validate_spawn_evaluator(evaluator):
    fn=evaluator.function
    if not inspect.isfunction(fn) or fn.__name__=="<lambda>" or fn.__qualname__!=fn.__name__:
        raise ValueError("spawn evaluator must be a named module-level function")
    if not evaluator.code_identity:
        raise ValueError("explicit evaluator code identity required")
    try:
        # Only the trusted Python SDK object is serialized; never bytes supplied by a project.
        pickle.dumps(evaluator)
    except (TypeError,AttributeError,pickle.PicklingError) as exc:
        raise ValueError("trusted evaluator not importable by spawn") from exc
    return evaluator
