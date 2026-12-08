from aetherexperiment.analysis import moments
def test_nearby_large_observations():
    values=[1e16,1e16+2,1e16+4]
    assert moments(values)["variance"]==4.0
