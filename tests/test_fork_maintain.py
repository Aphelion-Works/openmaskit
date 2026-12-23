"""Candidate validation must create gitignored runtime directories before pytest."""
import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def maintain(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'scripts'))
    module = importlib.import_module('maintain')
    state = tmp_path / 'host-runtime'
    state.mkdir()
    monkeypatch.setattr(module, 'STATE', state)
    return module, state


def test_validate_creates_candidate_runtime_before_pytest(maintain, monkeypatch, tmp_path):
    module, state = maintain
    candidate = tmp_path / 'candidate'
    candidate.mkdir()
    assert not (candidate / '.runtime').exists()
    seen = []

    def run(command, cwd=None, env=None, stdout=None, stderr=None, text=None):
        command = [str(part) for part in command]
        seen.append(command)
        if any(part.startswith('--basetemp=') for part in command):
            runtime = Path(cwd) / '.runtime'
            assert runtime.is_dir(), 'pytest --basetemp parent .runtime was missing'
            basetemp = runtime / 'pytest-temp'
            basetemp.mkdir(parents=False)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module.subprocess, 'run', run)
    module.validate(candidate, {})
    assert (candidate / '.runtime').is_dir()
    assert any('--basetemp=.runtime/pytest-temp' in command for command in seen)
    assert (state / 'candidate-check-1.log').is_file()
