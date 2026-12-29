from src.normalization import normalize, direction

def test_mile_normalization():
    assert normalize('I dey Mile Four') == 'i dey mile 4'
    assert normalize('M3 Guinness') == 'mile 3 guinness'

def test_direction():
    assert direction('I dey opposite the hospital') == 'opposite'
