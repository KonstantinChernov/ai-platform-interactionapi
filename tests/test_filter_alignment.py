"""Tests verifying filter alignment between /interactions and /interactions/export/dialogs."""

import inspect

from app.api.export import export_dialogs
from app.api.interactions import list_interactions

PAGINATION_PARAMS = {"offset", "limit", "db"}


def _extract_query_params(func: object) -> set[str]:
    """Extract query parameter names from a FastAPI endpoint function."""
    sig = inspect.signature(func)  # type: ignore[arg-type]
    return {name for name, param in sig.parameters.items() if name not in PAGINATION_PARAMS}


class TestFilterAlignment:
    """Ensure /interactions and /interactions/export/dialogs accept the same filters."""

    def test_interactions_and_export_share_same_filter_params(self) -> None:
        """Both endpoints must accept exactly the same set of filter parameters."""
        interactions_params = _extract_query_params(list_interactions)
        export_params = _extract_query_params(export_dialogs)

        missing_from_export = interactions_params - export_params
        missing_from_interactions = export_params - interactions_params

        assert (
            not missing_from_export
        ), f"Params in /interactions but missing from /export/dialogs: {missing_from_export}"
        assert (
            not missing_from_interactions
        ), f"Params in /export/dialogs but missing from /interactions: {missing_from_interactions}"

    def test_parameter_types_match(self) -> None:
        """Filter parameter annotations must be identical between both endpoints."""
        interactions_sig = inspect.signature(list_interactions)
        export_sig = inspect.signature(export_dialogs)

        interactions_params = {
            name: param.annotation
            for name, param in interactions_sig.parameters.items()
            if name not in PAGINATION_PARAMS
        }
        export_params = {
            name: param.annotation for name, param in export_sig.parameters.items() if name not in PAGINATION_PARAMS
        }

        for name in interactions_params:
            assert name in export_params, f"Param '{name}' missing from export endpoint"
            assert interactions_params[name] == export_params[name], (
                f"Type mismatch for '{name}': "
                f"interactions={interactions_params[name]}, export={export_params[name]}"
            )
