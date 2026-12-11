"""Tests for milo/__init__.py — lazy imports and __getattr__."""

from __future__ import annotations

import pickle
import types as stdlib_types

import pytest

import milo
import milo._errors as legacy_errors
import milo._types as legacy_types
import milo.errors as errors
import milo.input._reader as reader
import milo.schema
import milo.types as types


class TestLazyImports:
    def test_action_accessible(self):
        import milo

        Action = milo.Action
        from milo.types import Action as RealAction

        assert Action is RealAction

    def test_key_accessible(self):
        import milo

        Key = milo.Key
        from milo.types import Key as RealKey

        assert Key is RealKey

    def test_special_key_accessible(self):
        import milo

        assert milo.SpecialKey is not None

    def test_app_status_accessible(self):
        import milo
        from milo.types import AppStatus

        assert milo.AppStatus is AppStatus

    def test_render_target_accessible(self):
        import milo
        from milo.types import RenderTarget

        assert milo.RenderTarget is RenderTarget

    def test_field_type_accessible(self):
        import milo
        from milo.types import FieldType

        assert milo.FieldType is FieldType

    def test_field_spec_accessible(self):
        import milo
        from milo.types import FieldSpec

        assert milo.FieldSpec is FieldSpec

    def test_field_state_accessible(self):
        import milo
        from milo.types import FieldState

        assert milo.FieldState is FieldState

    def test_form_state_accessible(self):
        import milo
        from milo.types import FormState

        assert milo.FormState is FormState

    def test_screen_accessible(self):
        import milo
        from milo.types import Screen

        assert milo.Screen is Screen

    def test_transition_accessible(self):
        import milo
        from milo.types import Transition

        assert milo.Transition is Transition

    def test_reducer_result_accessible(self):
        import milo
        from milo.types import ReducerResult

        assert milo.ReducerResult is ReducerResult

    def test_call_accessible(self):
        import milo
        from milo.types import Call

        assert milo.Call is Call

    def test_put_accessible(self):
        import milo
        from milo.types import Put

        assert milo.Put is Put

    def test_select_accessible(self):
        import milo
        from milo.types import Select

        assert milo.Select is Select

    def test_fork_accessible(self):
        import milo
        from milo.types import Fork

        assert milo.Fork is Fork

    def test_delay_accessible(self):
        import milo
        from milo.types import Delay

        assert milo.Delay is Delay

    def test_builtin_actions_accessible(self):
        import milo
        from milo.types import BUILTIN_ACTIONS

        assert milo.BUILTIN_ACTIONS is BUILTIN_ACTIONS

    def test_milo_error_accessible(self):
        import milo
        from milo.errors import MiloError

        assert milo.MiloError is MiloError

    def test_input_error_accessible(self):
        import milo
        from milo.errors import InputError

        assert milo.InputError is InputError

    def test_state_error_accessible(self):
        import milo
        from milo.errors import StateError

        assert milo.StateError is StateError

    def test_form_error_accessible(self):
        import milo
        from milo.errors import FormError

        assert milo.FormError is FormError

    def test_app_error_accessible(self):
        import milo
        from milo.errors import AppError

        assert milo.AppError is AppError

    def test_flow_error_accessible(self):
        import milo
        from milo.errors import FlowError

        assert milo.FlowError is FlowError

    def test_error_code_accessible(self):
        import milo
        from milo.errors import ErrorCode

        assert milo.ErrorCode is ErrorCode

    def test_store_accessible(self):
        import milo
        from milo.state import Store

        assert milo.Store is Store

    def test_combine_reducers_accessible(self):
        import milo
        from milo.state import combine_reducers

        assert milo.combine_reducers is combine_reducers

    def test_app_accessible(self):
        import milo
        from milo.app import App

        assert milo.App is App

    def test_run_accessible(self):
        import milo
        from milo.app import run

        assert milo.run is run

    def test_render_html_accessible(self):
        import milo
        from milo.app import render_html

        assert milo.render_html is render_html

    def test_flow_screen_accessible(self):
        import milo
        from milo.flow import FlowScreen

        assert milo.FlowScreen is FlowScreen

    def test_flow_accessible(self):
        import milo
        from milo.flow import Flow

        assert milo.Flow is Flow

    def test_flow_state_accessible(self):
        import milo
        from milo.flow import FlowState

        assert milo.FlowState is FlowState

    def test_form_accessible(self):
        import importlib

        import milo

        # Verify __getattr__ resolves "form" to the function from milo.form module
        form_fn = importlib.import_module("milo.form").form
        # milo.form attribute should be callable (function), not a module
        result = milo.__getattr__("form")
        assert callable(result)
        assert result is form_fn

    def test_form_reducer_accessible(self):
        import milo
        from milo.form import form_reducer

        assert milo.form_reducer is form_reducer

    def test_help_renderer_accessible(self):
        import milo
        from milo.help import HelpRenderer

        assert milo.HelpRenderer is HelpRenderer

    def test_dev_server_accessible(self):
        import milo
        from milo.dev import DevServer

        assert milo.DevServer is DevServer

    def test_quit_accessible(self):
        import milo
        from milo.types import Quit

        assert milo.Quit is Quit

    def test_make_form_reducer_accessible(self):
        import milo
        from milo.form import make_form_reducer

        assert milo.make_form_reducer is make_form_reducer

    def test_unknown_attribute_raises(self):
        import milo

        with pytest.raises(AttributeError, match="module 'milo' has no attribute"):
            _ = milo.NonExistentAttribute12345

    def test_version(self):
        from importlib.metadata import version

        import milo

        assert milo.__version__ == version("milo-cli")

    def test_py_mod_gil(self):
        import milo

        assert milo._Py_mod_gil() == 0

    def test_all_contains_expected(self):
        import milo

        assert "Action" in milo.__all__
        assert "App" in milo.__all__
        assert "Store" in milo.__all__

    def test_lazy_import_manifest_matches_all_exports(self):
        import milo

        assert set(milo._LAZY_IMPORTS) == set(milo.__all__)


class TestNewExports:
    def test_retry_export(self):
        import milo

        assert hasattr(milo, "Retry")

    def test_invoke_result_export(self):
        import milo

        assert hasattr(milo, "InvokeResult")

    def test_cli_progress_export(self):
        import milo

        assert hasattr(milo, "CLIProgress")

    def test_check_export(self):
        import milo

        assert hasattr(milo, "Check")

    def test_doctor_report_export(self):
        import milo

        assert hasattr(milo, "DoctorReport")

    def test_run_doctor_export(self):
        import milo

        assert hasattr(milo, "run_doctor")

    def test_version_info_export(self):
        import milo

        assert hasattr(milo, "VersionInfo")

    def test_check_version_export(self):
        import milo

        assert hasattr(milo, "check_version")

    def test_install_completions_export(self):
        import milo

        assert hasattr(milo, "install_completions")


def _unpickle(blob: bytes):
    return pickle.loads(blob)  # noqa: S301


_TYPE_NAMES = (
    "BUILTIN_ACTIONS",
    "Action",
    "All",
    "AppStatus",
    "Batch",
    "Call",
    "Cmd",
    "Debounce",
    "Delay",
    "FieldSpec",
    "FieldState",
    "FieldType",
    "Fork",
    "FormState",
    "Key",
    "Put",
    "Quit",
    "Race",
    "ReducerResult",
    "RenderTarget",
    "Retry",
    "Screen",
    "Select",
    "Sequence",
    "SpecialKey",
    "Take",
    "TakeEvery",
    "TakeLatest",
    "TickCmd",
    "Timeout",
    "Transition",
    "TryCall",
    "ViewState",
    "compact_cmds",
)
_ERROR_NAMES = (
    "AppError",
    "ConfigError",
    "DevError",
    "ErrorCode",
    "FlowError",
    "FormError",
    "InputError",
    "MCPAppError",
    "MiloError",
    "PipelineError",
    "PluginError",
    "StateError",
    "format_error",
    "format_render_error",
)
_ERROR_HELPERS = ("_get_docs_url", "_get_error_code", "_get_hint")


def test_public_modules_expose_documented_names() -> None:
    assert types.__all__ == list(_TYPE_NAMES)
    assert errors.__all__ == list(_ERROR_NAMES)
    for name in _TYPE_NAMES:
        value = getattr(types, name)
        if name == "BUILTIN_ACTIONS":
            assert isinstance(value, frozenset)
            continue
        assert value.__module__ == "milo.types"
    for name in _ERROR_NAMES:
        assert hasattr(errors, name)
        assert getattr(errors, name).__module__ == "milo.errors"
    for name in _ERROR_HELPERS:
        assert name not in errors.__all__
        assert getattr(errors, name).__module__ == "milo.errors"


def test_legacy_paths_are_identical_objects() -> None:
    assert legacy_types.__all__ == types.__all__
    assert legacy_errors.__all__ == errors.__all__
    for name in _TYPE_NAMES:
        assert getattr(legacy_types, name) is getattr(types, name)
    for name in (*_ERROR_NAMES, *_ERROR_HELPERS):
        assert getattr(legacy_errors, name) is getattr(errors, name)
    assert milo.Action is types.Action
    assert milo.MiloError is errors.MiloError
    assert milo.format_error is errors.format_error


def test_pickle_roundtrip_accepts_public_and_legacy_paths() -> None:
    action = types.Action("GO", payload=1)
    blob = pickle.dumps(action, protocol=0)
    assert b"milo.types" in blob
    assert _unpickle(blob) == action
    assert type(_unpickle(blob)) is types.Action
    legacy = blob.replace(b"milo.types", b"milo._types")
    restored = _unpickle(legacy)
    assert restored == action
    assert type(restored) is types.Action

    code = errors.ErrorCode.APP_RENDER
    code_blob = pickle.dumps(code, protocol=0)
    assert b"milo.errors" in code_blob
    assert _unpickle(code_blob) is code
    assert _unpickle(code_blob.replace(b"milo.errors", b"milo._errors")) is code

    class_blob = pickle.dumps(errors.MiloError, protocol=0)
    assert b"milo.errors" in class_blob
    assert _unpickle(class_blob) is errors.MiloError
    assert _unpickle(class_blob.replace(b"milo.errors", b"milo._errors")) is errors.MiloError


def test_repr_uses_the_public_module() -> None:
    assert repr(types.Action) == "<class 'milo.types.Action'>"
    assert repr(errors.MiloError) == "<class 'milo.errors.MiloError'>"
    assert repr(types.Action("GO")) == "Action(type='GO', payload=None)"


def test_stdlib_types_stays_distinct_from_milo_types() -> None:
    assert stdlib_types.UnionType is type(int | str)
    assert stdlib_types is milo.schema.types
    assert reader.TracebackType is stdlib_types.TracebackType
    assert not hasattr(stdlib_types, "Action")
    assert types.Action.__module__ == "milo.types"
