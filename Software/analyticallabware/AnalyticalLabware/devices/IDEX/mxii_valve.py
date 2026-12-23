try:
    # running SerialLabware 2
    from SerialLabware import IDEXMXIIValve  # noqa: F401
except ImportError:
    from .mxii_valve_sl1 import IDEXMXIIValve  # noqa: F401
