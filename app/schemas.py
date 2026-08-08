from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Urgency = Literal["P1", "P2", "P3", "P4"]
Category = Literal[
    "Bug",
    "Feature Request",
    "How-To",
    "Performance",
    "Billing",
    "Integration",
    "Onboarding",
    "Data Loss",
]
RiskSeverity = Literal["Low", "Medium", "High", "Critical"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TicketInput(StrictModel):
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)


class KBDocument(StrictModel):
    path: str = Field(min_length=1)
    content: str = Field(min_length=1)


class KnowledgeBaseMatch(StrictModel):
    matched: bool
    path: str | None = None
    section: str | None = None
    score: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def require_reference_for_match(self):
        if self.matched and (not self.path or not self.section or self.score is None):
            raise ValueError("matched knowledge-base results require path, section, and score")
        return self


class TriageLLMResult(StrictModel):
    product: str = Field(min_length=1)
    product_area: str = Field(min_length=1)
    category: Category
    urgency: Urgency
    reasoning: str = Field(min_length=1)
    known_issue: bool
    knowledge_base: KnowledgeBaseMatch
    first_response: str = Field(min_length=1)


class TriageResult(TriageLLMResult):
    ticket_id: str = Field(min_length=1)
    recommended_team: str = Field(min_length=1)


class AccountRisk(StrictModel):
    risk_type: str = Field(min_length=1)
    severity: RiskSeverity
    explanation: str = Field(min_length=1)
    ticket_id: str | None = None
    evidence_quote: str | None = None

    @model_validator(mode="after")
    def require_ticket_and_quote_together(self):
        if bool(self.ticket_id) != bool(self.evidence_quote):
            raise ValueError("ticket_id and evidence_quote must be provided together")
        return self


class AccountHealthLLMResult(StrictModel):
    executive_summary: str = Field(min_length=1)
    risks: list[AccountRisk]
    talking_points: list[str] = Field(min_length=1)


class AccountHealthResult(AccountHealthLLMResult):
    account_id: str = Field(min_length=1)
