from src.intent_detection import detect_intent

def test_route_intent(): assert detect_intent('From Mile 4 to City Chemist') == 'route'
def test_pickup_intent(): assert detect_intent('Come pick me for Foncha') == 'pickup'
def test_destination_intent(): assert detect_intent('Take me to Nkwen') == 'destination'
