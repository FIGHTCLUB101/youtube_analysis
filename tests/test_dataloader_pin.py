import pytest
torch = pytest.importorskip('torch')
from main import set_dataloader_pin_memory_policy


def test_dataloader_pin_policy_applies():
    # Ensure the policy wrapper is installed
    set_dataloader_pin_memory_policy()

    # Create a tiny dataset and DataLoader, ensure pin_memory equals accelerator availability
    ds = list(range(4))
    dl = torch.utils.data.DataLoader(ds, batch_size=1, num_workers=0)

    assert hasattr(dl, 'pin_memory')
    assert dl.pin_memory == (bool(getattr(torch, 'accelerator', None) and torch.accelerator.is_available()))
