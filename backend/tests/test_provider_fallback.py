import asyncio
import json
import time
from types import SimpleNamespace
import httpx
import pytest
from rag.generator import Generator

SOURCES = [{'id': 'page', 'citation': 1, 'text': 'Heat flows from hot to cold.'}]
VALID = {'answer': '## Short answer\nHeat flows from hot to cold [1].', 'supported': True, 'citations': [1]}


def generator():
    value = Generator('', 'fake', 'test-key')
    value.client = SimpleNamespace()
    return value


def test_primary_groq_answer_is_validated_and_does_not_call_fallback():
    value = generator()
    async def primary(*args): return VALID
    async def fallback(*args): raise AssertionError('Fallback should not run')
    value._groq, value._gemini = primary, fallback
    result = asyncio.run(value.answer('What is heat?', SOURCES))
    assert result['provider'] == 'groq' and result['sources'] == SOURCES


@pytest.mark.parametrize('invalid', [True, False])
def test_invalid_citations_or_provider_failure_fall_back(invalid):
    value = generator()
    async def primary(*args):
        if invalid: return {**VALID, 'citations': [99]}
        raise httpx.ConnectError('transient provider failure')
    async def fallback(*args): return VALID
    value._groq, value._gemini = primary, fallback
    assert asyncio.run(value.answer('Heat?', SOURCES))['provider'] == 'gemini'


def test_evidence_abstention_is_not_overridden_by_another_model():
    value = generator()
    async def primary(*args): return {'answer': 'Not enough evidence.', 'supported': False, 'citations': []}
    async def fallback(*args): raise AssertionError('Do not shop for a more confident answer')
    value._groq, value._gemini = primary, fallback
    assert not asyncio.run(value.answer('Question?', SOURCES))['supported']


def test_rate_limited_primary_is_skipped_without_key_rotation():
    value = generator(); value.cooldown['groq'] = time.monotonic() + 60
    async def primary(*args): raise AssertionError('Cooling down')
    async def fallback(*args): return VALID
    value._groq, value._gemini = primary, fallback
    assert asyncio.run(value.answer('Heat?', SOURCES))['provider'] == 'gemini'


def test_vision_request_keeps_page_images_and_citation_labels(monkeypatch):
    captured = {}
    def handler(request):
        captured.update(json.loads(request.content))
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(VALID)}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr('rag.generator.httpx.AsyncClient', lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    value = Generator('', 'fake', 'test-key', 'text-model', 'vision-model')
    asyncio.run(value.answer('Heat?', [{**SOURCES[0], 'page_number': 4}], images=[{'page': 4, 'citations': [1], 'data': b'png-image'}]))
    assert captured['model'] == 'vision-model'
    content = captured['messages'][1]['content']
    assert any(row.get('image_url', {}).get('url', '').startswith('data:image/png;base64,') for row in content)
    assert 'PDF page 4' in content[1]['text']
    assert captured['response_format'] == {'type': 'json_object'}


def test_all_unavailable_returns_safe_error_without_provider_details():
    value = generator()
    async def failure(*args): raise httpx.ConnectError('private implementation details')
    value._groq = value._gemini = failure
    with pytest.raises(RuntimeError, match='temporarily unavailable') as error:
        asyncio.run(value.answer('Heat?', SOURCES))
    assert 'private' not in str(error.value)


def test_numeric_citation_glyphs_normalize_but_unknown_sources_still_fail():
    result = Generator._validate({**VALID, 'answer': 'Heat flows 【1】.'}, SOURCES)
    assert result['answer'] == 'Heat flows [1].'
    with pytest.raises(ValueError):
        Generator._validate({**VALID, 'answer': 'Heat 【99】.'}, SOURCES)


def test_vision_budget_excludes_ocr_pages_not_sent_to_primary():
    value = generator(); seen = {}
    async def primary(payload, images):
        seen['pages'] = [page['page'] for page in images]
        seen['citations'] = [row['citation'] for row in payload['excerpts']]
        return VALID
    value._groq = primary
    sources = [{**SOURCES[0], 'page_number': page, 'citation': page} for page in [1, 2, 3]]
    result = asyncio.run(value.answer('Heat?', sources, images=[{'page': page, 'citations': [page], 'data': b'png'} for page in [1, 2, 3]]))
    assert result['provider'] == 'groq'
    assert seen == {'pages': [1, 2], 'citations': [1, 2]}
