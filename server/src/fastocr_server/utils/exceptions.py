from typing import ParamSpec

# mypy: ignore-errors
P = ParamSpec("P", bound=ValueError.__init__)


class ReportStatusError(ValueError):
    # mypy: ignore-errors
    def __init__(*args: P.args, **kwargs: P.kwargs) -> None:  # real signature unknown
        pass


class ReportRejectError(ValueError):
    # mypy: ignore-errors
    def __init__(*args: P.args, **kwargs: P.kwargs) -> None:  # real signature unknown
        pass
