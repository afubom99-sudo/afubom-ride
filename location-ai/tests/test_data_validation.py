from src.data_validation import validate_landmarks
from config.settings import ROOT

def test_dataset_validation():
    issues,count=validate_landmarks(ROOT/'datasets'/'raw'/'landmarks.csv')
    assert count >= 100
    assert not issues
