from src.entity_extraction import extract_mentions

def test_route_extraction():
    result=extract_mentions('From Mile 4 to City Chemist')
    assert 'mile 4' in result['pickup_mention']
    assert 'city chemist' in result['destination_mention']
