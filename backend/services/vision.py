"""Real Gemini image recognition. Never returns fabricated recognition when API unavailable."""
import os
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError
load_dotenv(Path(__file__).resolve().parents[2] / '.env')
Category = Literal['Electronics','Furniture','Clothing','Books','Plastic','Glass','Metal','Paper','Home Essentials','Other']

class IdentifiedObject(BaseModel):
    item_name: str
    category: Category
    condition: Literal['excellent','good','fair','poor','unknown']
    materials: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0,le=1)
    description: str
    estimated_count: int = Field(default=1,ge=1,le=100)

class IdentificationResult(BaseModel):
    objects: list[IdentifiedObject]
    notes: str = ''

def identify_item(image_bytes:bytes,mime_type:str,selected_category:str='Other',image_mode:str='single',language:str='en')->dict:
    key=os.getenv('GEMINI_API_KEY','').strip()
    if not key:
        raise RuntimeError('Real photo recognition needs GEMINI_API_KEY in the root .env. You may still enter item details manually for recommendations.')
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError('Google GenAI SDK missing. Install backend/requirements.txt.') from exc
    prompt=f'''You are inspecting an uploaded household item photo for ReVive AI.
User-selected category: {selected_category}. Photo mode: {image_mode}.
Return strict JSON matching the schema. In SINGLE mode identify the primary item.
In GROUP mode list EVERY distinguishable household object individually (up to 12) even if mixed category, one record per item type. Use estimated_count if similar items repeat.
Select categories only from Electronics, Furniture, Clothing, Books, Plastic, Glass, Metal, Paper, Home Essentials, Other.
Infer visual condition conservatively: excellent, good, fair, poor, or unknown if not visually knowable.
Do NOT assert whether electronics work merely by looking. Do NOT invent brand, internal faults, materials or condition not observable.
Confidence is an uncalibrated model estimate, not measured accuracy. If not identifiable, return object name 'Unclear item', category Other, condition unknown, confidence 0.
Separate multiple visible objects, and do not blindly adopt the user's selected category when photo shows different objects.'''
    output_language={'en':'English','te':'Telugu','hi':'Hindi'}.get(language,'English')
    prompt += f'\nWrite item_name, description, materials and notes in {output_language}. Keep category and condition as the exact English schema enum values.'
    try:
        client=genai.Client(api_key=key)
        answer=client.models.generate_content(
          model=os.getenv('GEMINI_MODEL','gemini-2.5-flash'),
          contents=[types.Part.from_text(text=prompt),types.Part.from_bytes(data=image_bytes,mime_type=mime_type)],
          config=types.GenerateContentConfig(response_mime_type='application/json',response_schema=IdentificationResult),
        )
        if not answer.text: raise RuntimeError('The vision API returned an empty response.')
        result=IdentificationResult.model_validate_json(answer.text)
        return {**result.model_dump(),'source':'gemini','model':os.getenv('GEMINI_MODEL','gemini-2.5-flash')}
    except ValidationError as exc:
        raise RuntimeError('The vision API response did not match the expected format.') from exc
    except RuntimeError: raise
    except Exception as exc:
        raise RuntimeError(f'Vision API error: {type(exc).__name__}: {str(exc)[:200]}') from exc
