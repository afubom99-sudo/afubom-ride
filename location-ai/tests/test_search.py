from src.repository import LandmarkRepository
from src.search_engine import HybridSearch
from config.settings import DB_PATH

def test_exact_search():
    engine=HybridSearch(LandmarkRepository(DB_PATH)); result=engine.search('Foncha Junction')
    assert result and result[0]['name']=='Foncha Junction'
