from pathlib import Path

import pytest

from src.evaluation.checkpoints import inventory, weighted_loss


def test_weighting_uses_supervised_tokens():
    assert weighted_loss([{'loss': 1., 'supervised_tokens': 1}, {'loss': 3., 'supervised_tokens': 3}]) == 2.5
    with pytest.raises(ValueError):
        weighted_loss([{'loss': float('nan'), 'supervised_tokens': 1}])


def test_original_checkpoints_and_duplicate_selection():
    phase = Path('reports/iris-mk0/runs/20261203-024830/train-20261203-030042').resolve()
    found, selected = inventory(phase)
    assert [i['step'] for i in selected] == [5, 10, 15, 20, 25, 30]
    assert all(Path(i['checkpoint']).parent == phase for i in selected)
    assert selected[-1]['checkpoint'].endswith('checkpoint-0240-final')
    assert sum(i['reason'] == 'identical duplicate optimizer step' for i in found) == 1
    assert sum(i['reason'] == 'resume verification' for i in found) == 2
