import json
from types import SimpleNamespace

import pytest
from google.genai import errors as genai_errors
from pydantic import SecretStr

import backend.integrations.gemini.client as gemini_client_module
from backend.core.config import Settings
from backend.integrations.gemini import GeminiAnalysisClient
from backend.schemas.analysis import (
    FindingStatus,
    GeminiAnalysisResult,
    LegalReference,
    RiskLevel,
)


def make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "database_url": (
            "postgresql+asyncpg://postgres:test-password@"
            "db.project.supabase.co:5432/postgres?ssl=require"
        ),
        "supabase_url": "https://project.supabase.co",
        "supabase_service_role_key": SecretStr("test-service-role-key"),
        "gemini_api_key": "test-gemini-key",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_gemini_schema_has_no_additional_properties_conflict() -> None:
    schema = GeminiAnalysisResult.model_json_schema()
    assert "additionalProperties" not in schema
    assert "findings" in schema["properties"]


@pytest.mark.asyncio
async def test_gemini_client_parses_fenced_json_and_normalizes_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    payload = {
        "findings": [
            {
                "clause_text": "Cláusula 5 - Multa rescisória de 50%.",
                "category": "Multa rescisória desproporcional " * 5,
                "description": "Multa potencialmente elevada.",
                "risk_level": "HIGH",
                "status": "IDENTIFIED",
                "confidence": 1.4,
                "review_required": True,
                "suggestion": "Avaliar redução para patamar razoável.",
                "references": [
                    {
                        "norm_identifier": "CC Art. 413",
                        "title": "Código Civil",
                        "canonical_url": "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
                    },
                    {
                        "norm_identifier": "Lei Inventada 999",
                        "title": "Norma Inexistente",
                        "canonical_url": "https://example.com/fake",
                    },
                ],
            },
            {
                "clause_text": "Cláusula 8 - Foro de eleição.",
                "category": "Foro",
                "description": "Indício sem base normativa anexada.",
                "risk_level": "moderate",
                "status": "indication",
                "confidence": 0.75,
                "review_required": False,
                "suggestion": "Conferir aplicabilidade.",
                "references": [],
            },
        ],
        "disclaimer": "Análise assistiva.",
    }

    class FakeModels:
        async def generate_content(self, **kwargs: object) -> SimpleNamespace:
            captured["call"] = kwargs
            return SimpleNamespace(
                text=f"```json\n{json.dumps(payload, ensure_ascii=False)}\n```",
                candidates=[],
            )

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            captured["init"] = kwargs
            self.aio = SimpleNamespace(models=FakeModels())

    monkeypatch.setattr(gemini_client_module.genai, "Client", FakeClient)

    allowed_ref = LegalReference(
        norm_identifier="CC Art. 413",
        title="Código Civil",
        canonical_url="https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    )
    result = await GeminiAnalysisClient(make_settings()).analyze(
        "Contrato teste", [allowed_ref]
    )

    config = captured["call"]["config"]
    assert captured["init"]["http_options"].api_version == "v1beta"
    assert config.response_json_schema is not None
    assert config.response_schema is None
    assert len(result.findings) == 2

    first = result.findings[0]
    assert len(first.category) == 100
    assert first.risk_level == RiskLevel.HIGH
    assert first.status == FindingStatus.IDENTIFIED
    assert first.confidence == 1.0
    assert first.references == [allowed_ref]

    second = result.findings[1]
    assert second.status == FindingStatus.INCONCLUSIVE
    assert second.risk_level == RiskLevel.LOW
    assert second.review_required is True
    assert second.confidence == 0.2


@pytest.mark.asyncio
async def test_gemini_client_reports_specific_api_error_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModels:
        async def generate_content(self, **kwargs: object) -> SimpleNamespace:
            raise genai_errors.APIError(
                404,
                {"error": {"message": "models/gemini-3.6-flash is not found"}},
                None,
            )

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            self.aio = SimpleNamespace(models=FakeModels())

    monkeypatch.setattr(gemini_client_module.genai, "Client", FakeClient)

    result = await GeminiAnalysisClient(make_settings()).analyze("Contrato teste", [])
    assert result.findings == []
    assert "não encontrado ou indisponível" in result.disclaimer
