from typing import Any


class SocialRecordTemplate:
    id = "social_record"
    name = "Registro de atendimento (assistência social)"
    description = (
        "Estrutura a fala do atendimento em um registro com campos padronizados."
    )

    def prompt(self, transcript_text: str) -> str:
        return (
            "Você é um assistente que transforma a fala de um atendimento em um "
            "registro estruturado. A partir da transcrição abaixo, extraia os campos "
            "do schema. Não invente dados; se algo não foi dito, deixe null.\n\n"
            f"Transcrição:\n{transcript_text}"
        )

    def json_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "resumo": {"type": "string"},
                "demandas_identificadas": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "encaminhamentos": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "observacoes": {"type": ["string", "null"]},
            },
            "required": [
                "resumo",
                "demandas_identificadas",
                "encaminhamentos",
                "observacoes",
            ],
        }
