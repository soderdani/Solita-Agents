import inspect
from functools import wraps
from typing import Any, Callable, Union, get_args, get_origin, get_type_hints

_TYPE_MAP = {
    str: "string",
    int: "integer",
    float: "number",
    bool: "boolean",
    list: "array",
    dict: "object",
}


def _to_json_schema(annotation) -> dict:
    origin = get_origin(annotation)
    if origin is Union:
        args = [a for a in get_args(annotation) if a is not type(None)]
        if args:
            return _to_json_schema(args[0])
    return {"type": _TYPE_MAP.get(annotation, "string")}


def tool(fn: Callable) -> Callable:
    """
    Decorator that marks a function as an agent tool.
    Generates a OpenAI Function-schema automatically from type hints and docstrings.
    """
    hints = get_type_hints(fn)
    sig = inspect.signature(fn)
    description = inspect.getdoc(fn) or ""

    properties: dict[str, dict] = {}
    required: list[str] = []

    for param_name, param in sig.parameters.items():
        if param_name == "self":
            continue
        annotation = hints.get(param_name, str)
        properties[param_name] = _to_json_schema(annotation)
        if param.default is inspect.Parameter.empty:
            required.append(param_name)

    schema: dict[str, Any] = {
        "type": "function",
        "function": {
            "name": fn.__name__,
            "description": description,
        },
    }

    if properties:
        schema["function"]["parameters"] = {
            "type": "object",
            "properties": properties,
            "required": required,
        }

    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)

    wrapper.schema = schema
    wrapper.is_tool = True
    return wrapper
