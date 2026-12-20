"""R5 language names must not change the canonical API enums or R1 rules."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.phase2_recommender import evaluate
from backend.rate_limit import reset_rate_limits_for_tests
from io import BytesIO
from PIL import Image

@pytest.mark.parametrize("language", ["en","te","hi"])
def test_photo_language_forwarding(language,monkeypatch,tmp_path):
    monkeypatch.setenv("REVIVE_DB_PATH", str(tmp_path/"test.sqlite3"))
    reset_rate_limits_for_tests()
    from backend.routes import ai
    seen={}
    def mock_identify(data,mime,selected_category,image_mode,language):
        seen.update(language=language,category=selected_category,mode=image_mode)
        return {"objects":[{"item_name":{"en":"Book","hi":"किताब","te":"పుస్తకం"}[language],"category":"Books","condition":"good","estimated_count":1}]}
    monkeypatch.setattr(ai,"identify_item",mock_identify)
    image=BytesIO()
    Image.new("RGB",(10,10)).save(image,format="PNG")
    with TestClient(app) as client:
        r=client.post("/api/ai/analyze",data={"language":language,"category":"Books","mode":"single"},files={"file":("test.png",image.getvalue(),"image/png")})
    assert r.status_code==200
    assert seen=={"language":language,"category":"Books","mode":"single"}
    assert r.json()["objects"][0]["category"]=="Books"

@pytest.mark.parametrize("note",["దానం చేయాలి","दान करना है","donate"])
def test_multilingual_preference(note):
    result=evaluate("Book","Books","good",{"readable":"yes"},notes=note)
    assert result["recommended_action"]=="DONATE"
    assert result["inferred_preference_from_note"]=="DONATE"
