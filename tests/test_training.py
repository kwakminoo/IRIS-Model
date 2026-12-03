import pytest
from src.training.data import preserved_batch, read_rows


def test_label_preservation_and_no_truncation():
    row = {'sample_id': 'check', 'input_ids': [10, 20, 30], 'attention_mask': [1, 1, 1], 'labels': [-100, 20, 30]}
    batch = preserved_batch(row, 4, 0)
    assert batch == {'input_ids': [[10, 20, 30, 0]], 'attention_mask': [[1, 1, 1, 0]], 'labels': [[-100, 20, 30, -100]]}
    assert row['labels'] == [-100, 20, 30]
    with pytest.raises(ValueError, match='truncation forbidden'):
        preserved_batch(row, 2, 0)
    with pytest.raises(ValueError):
        preserved_batch({**row, 'labels': [-100, 21, 30]}, 4, 0)
    with pytest.raises(ValueError):
        read_rows('test')
