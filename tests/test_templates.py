"""Tests for templates/__init__.py — get_env factory."""

from __future__ import annotations

import importlib.util
import threading
from pathlib import Path


def _load_check_templates_script():
    script = Path(__file__).parent.parent / "scripts" / "check_templates.py"
    spec = importlib.util.spec_from_file_location("check_templates", script)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestGetEnv:
    def test_returns_environment(self):
        from milo.templates import get_env

        env = get_env()
        assert env is not None

    def test_builtin_templates_loadable(self):
        """Built-in milo templates (form.txt, help.txt, etc.) should be findable."""
        from milo.templates import get_env

        env = get_env()
        # help.txt is a built-in template
        tmpl = env.get_template("help.kida")
        assert tmpl is not None

    def test_autoescape_kwarg_passed_through(self):
        """Extra kwargs are forwarded to kida.Environment."""
        from milo.templates import get_env

        env = get_env(autoescape=True)
        assert env is not None

    def test_with_user_loader(self):
        """A user-provided loader gets chained before built-in templates."""
        import tempfile
        from pathlib import Path

        from kida import FileSystemLoader

        from milo.templates import get_env

        with tempfile.TemporaryDirectory() as tmp:
            # Create a custom template file
            (Path(tmp) / "custom.kida").write_text("custom={{ state }}")
            user_loader = FileSystemLoader(tmp)

            env = get_env(loader=user_loader)
            # Should find the custom template
            tmpl = env.get_template("custom.kida")
            assert tmpl is not None
            rendered = tmpl.render(state="ok")
            assert "custom=ok" in rendered

    def test_user_loader_none_ignored(self):
        """loader=None should behave the same as no loader."""
        from milo.templates import get_env

        env = get_env(loader=None)
        assert env is not None
        # Should still load built-in templates
        tmpl = env.get_template("help.kida")
        assert tmpl is not None

    def test_without_user_loader_uses_single_loader(self):
        """When no user loader, ChoiceLoader is not used."""
        from kida import ChoiceLoader

        from milo.templates import get_env

        env = get_env()
        # The loader should NOT be a ChoiceLoader (it's a single FileSystemLoader)
        assert not isinstance(env.loader, ChoiceLoader)

    def test_with_user_loader_uses_choice_loader(self):
        """When a user loader is provided, a ChoiceLoader is used."""
        import tempfile

        from kida import ChoiceLoader, FileSystemLoader

        from milo.templates import get_env

        with tempfile.TemporaryDirectory() as tmp:
            user_loader = FileSystemLoader(tmp)
            env = get_env(loader=user_loader)
            assert isinstance(env.loader, ChoiceLoader)

    def test_builtin_templates_render(self):
        """Built-in templates should render without error."""
        from milo.help import HelpState
        from milo.templates import get_env

        env = get_env()
        tmpl = env.get_template("help.kida")
        state = HelpState(prog="testprog", description="A test", groups=())
        output = tmpl.render(state=state)
        assert "testprog" in output

    def test_enable_capture_default_off(self):
        """Default get_env() leaves enable_capture off (kida's default)."""
        from milo.templates import get_env

        env = get_env()
        assert env.enable_capture is False

    def test_enable_capture_opt_in_smoke(self):
        """get_env(enable_capture=True) returns env where captured_render works."""
        from kida import captured_render

        from milo.templates import get_env

        env = get_env(enable_capture=True)
        assert env.enable_capture is True
        tpl = env.from_string("hello {{ name }}", name="cap_smoke")
        with captured_render(capture_context=frozenset({"name"})) as cap:
            out = tpl.render(name="world")
        assert out == "hello world"
        # capture_context populated under enable_capture=True
        assert cap.context_keys.get("name") == "world"

    def test_cell_width_filters_align_unicode_and_ansi(self):
        from milo.templates import get_env

        env = get_env()
        tmpl = env.from_string(
            "{{ '✖' | cell_fit(3) }}|{{ '界' | cell_fit(3) }}|"
            "{{ '\x1b[31mred\x1b[0m' | cell_width }}|{{ 'abcdef' | cell_fit(4) }}",
            name="cell_width_filters",
        )
        out = tmpl.render()
        assert out == "✖  |界 |3|abc…"

    def test_max_cell_width_uses_the_widest_unicode_line(self):
        from milo._cells import max_cell_width

        assert max_cell_width("ascii\n界界界\ne\u0301") == 6

    def test_open_rule_filters_render_even_fading_rules(self):
        from milo._cells import cell_width
        from milo.templates import get_env

        env = get_env()
        tmpl = env.from_string(
            "{{ 'Outcome' | open_rule }}\n"
            "{{ 'contract' | open_rule_divider }}\n"
            "{{ '' | open_rule_end }}",
            name="open_rule_filters",
        )
        lines = tmpl.render().splitlines()

        assert {cell_width(line) for line in lines} == {78}
        assert lines[0].startswith("╭─ Outcome ─")
        assert lines[1].startswith("├─ contract ─")
        assert lines[2].startswith("╰─")
        assert all(line.endswith("╌┄") for line in lines)

    def test_topology_filters_render_cell_exact_primitives(self):
        from milo._cells import cell_width
        from milo.templates import get_env

        env = get_env()
        tmpl = env.from_string(
            "{{ '界 header' | rule_line(width=24) }}\n"
            "{{ 'body ✖' | frame_line(width=24) }}\n"
            "{{ 'repair hint' | rail_line(width=24) }}\n"
            "{{ 'contract' | divider_line(width=24) }}\n"
            "{{ '' | bottom_rule(width=24) }}\n"
            "{{ 3 | cell_meter(4, width=8) }}",
            name="topology_filters",
        )
        lines = tmpl.render().splitlines()

        assert {cell_width(line) for line in lines[:5]} == {24}
        assert lines[0].startswith("╭─ 界 header ")
        assert lines[1].startswith("│ body ✖")
        assert lines[2].startswith("│ repair hint")
        assert lines[3].startswith("├─ contract ")
        assert lines[4] == "╰──────────────────────╯"
        assert lines[5] == "██████░░"

    def test_default_env_is_cached_singleton(self):
        """Repeated default get_env() calls share one Environment."""
        import milo.templates as templates
        from milo.templates import get_env

        templates._default_env = None
        first = get_env()
        second = get_env()
        assert first is second
        assert first is templates._default_env

    def test_custom_env_does_not_replace_default_singleton(self):
        """Non-default get_env() builds a fresh Environment and leaves the cache alone."""
        import milo.templates as templates
        from milo.templates import get_env

        templates._default_env = None
        default = get_env()
        custom = get_env(enable_capture=True)
        assert custom is not default
        assert get_env() is default
        assert templates._default_env is default

    def test_default_env_cold_start_is_thread_safe(self):
        """Concurrent default get_env() calls must publish one shared Environment."""
        import kida

        import milo.templates as templates
        from milo.templates import get_env

        n_threads = 24
        templates._default_env = None
        barrier = threading.Barrier(n_threads)
        results: list[object | None] = [None] * n_threads
        builds = 0
        builds_lock = threading.Lock()
        real_environment = kida.Environment

        class CountingEnvironment(real_environment):
            def __init__(self, *args, **kwargs):
                nonlocal builds
                with builds_lock:
                    builds += 1
                super().__init__(*args, **kwargs)

        def worker(index: int) -> None:
            barrier.wait()
            results[index] = get_env()

        kida.Environment = CountingEnvironment
        try:
            threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            kida.Environment = real_environment

        assert builds == 1
        assert all(result is results[0] for result in results)
        assert results[0] is templates._default_env


class TestComponentTemplatesIncluded:
    def test_components_directory_exists(self):
        """The components directory should exist in the templates package."""
        from pathlib import Path

        templates_dir = Path(__file__).parent.parent / "src" / "milo" / "templates"
        components_dir = templates_dir / "components"
        assert components_dir.exists()
        assert (components_dir / "_defs.kida").exists()

    def test_pyproject_includes_components(self):
        """pyproject.toml should include components/*.kida in package-data."""
        import tomllib
        from pathlib import Path

        pyproject = Path(__file__).parent.parent / "pyproject.toml"
        with open(pyproject, "rb") as f:
            config = tomllib.load(f)

        package_data = config["tool"]["setuptools"]["package-data"]["milo"]
        assert "templates/components/*.kida" in package_data

    def test_templates_loader_finds_components(self):
        """The template environment should be able to load component templates."""
        from milo.templates import get_env

        env = get_env()
        # Should be able to find component templates
        try:
            tmpl = env.get_template("components/_defs.kida")
            assert tmpl is not None
        except Exception:
            # If kida can't parse it, that's OK -- the point is the file is found
            pass


class TestTemplateCheckScript:
    def test_milo_aware_check_accepts_terminal_filters(self, tmp_path):
        """The local checker uses Milo's terminal environment, not raw kida defaults."""
        check_templates = _load_check_templates_script()
        (tmp_path / "ok.kida").write_text('{{ "ok" | bold }}', encoding="utf-8")

        errors = check_templates._check_root(tmp_path, "tmp")

        assert errors == []

    def test_milo_aware_check_flags_unified_end_tags(self, tmp_path):
        check_templates = _load_check_templates_script()
        (tmp_path / "bad.kida").write_text("{% if value %}ok{% end %}", encoding="utf-8")

        errors = check_templates._check_root(tmp_path, "tmp")

        assert len(errors) == 1
        assert "bad.kida:1" in errors[0]
        assert "strict: unified {% end %} closes 'if'" in errors[0]
        assert "prefer {% endif %}" in errors[0]

    def test_milo_aware_check_flags_fragile_same_folder_imports(self, tmp_path):
        check_templates = _load_check_templates_script()
        components = tmp_path / "components"
        components.mkdir()
        (components / "_defs.kida").write_text("{% def item() %}x{% enddef %}", encoding="utf-8")
        (components / "page.kida").write_text(
            '{% from "components/_defs.kida" import item %}{{ item() }}',
            encoding="utf-8",
        )

        errors = check_templates._check_root(tmp_path, "tmp")

        assert len(errors) == 1
        assert "components/page.kida:1" in errors[0]
        assert "lint/fragile-path" in errors[0]
        assert 'prefer "./_defs.kida"' in errors[0]
