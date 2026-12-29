from src.ambiguity import ambiguity_action

def test_hospital_is_ambiguous():
    candidates=[{'name':'PMI District Hospital','retrieval_score':80},{'name':'Bamenda Regional Hospital','retrieval_score':79}]
    assert ambiguity_action('I dey near the hospital',candidates,80,1)=='ask_for_clarification'
