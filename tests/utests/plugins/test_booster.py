import pytest

from app.harrie5.plugins.booster import transform


@pytest.mark.parametrize(
    "inp,out",
    [
        ((True, True), 1),
        ((True, False), 1),
        ((False, True), 1),
        ((False, False), 0),
        ((True, 4), 4),
        ((True, 0), 1),
        ((False, 0), 0),
        ((False, 1), 1),
        ((False, 1), 1),
        ((None, None), 0),
    ],
)
def test_booster_backwards_compatibility(inp, out):
    actual_out = transform(vaccination_number_3_booster=inp[0], vaccination_booster=inp[1])
    assert actual_out == {"booster": out}
    assert isinstance(actual_out['booster'], int)
