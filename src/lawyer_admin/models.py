"""Pydantic v2 schemas for capability inputs and outputs.

Every capability has an explicit input model and an explicit output model. These
schemas double as documentation and as runtime validation — the LLM is asked to
emit JSON matching the output schema, and we coerce it through Pydantic.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Jurisdiction(StrEnum):
    SG = "SG"
    EW = "EW"
    OTHER = "OTHER"


class Urgency(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class PrejudiceBasis(StrEnum):
    WITH_PREJUDICE = "with_prejudice"
    WITHOUT_PREJUDICE = "without_prejudice"
    UNMARKED = "unmarked"


# ---------------------------------------------------------------------------
# Common
# ---------------------------------------------------------------------------


class GroundingSnippet(BaseModel):
    """A single retrieved knowledge-base snippet that grounded the output."""

    source_path: str
    title: str
    snippet: str
    score: float | None = None


class ValidationIssue(BaseModel):
    severity: str = Field(description="error | warning | info")
    code: str
    message: str
    field: str | None = None


class CapabilityResult(BaseModel):
    """Wrapper around any capability output, carrying grounding + validation."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    capability: str
    output: dict
    grounding: list[GroundingSnippet] = []
    validation_issues: list[ValidationIssue] = []
    rendered_markdown: str | None = None
    retried_once: bool = False


# ---------------------------------------------------------------------------
# 1. Client Intake
# ---------------------------------------------------------------------------


class IntakeInput(BaseModel):
    free_text: str = Field(
        description="The client's raw description of their situation."
    )
    jurisdiction: Jurisdiction = Jurisdiction.SG
    intake_date: date | None = None


class Party(BaseModel):
    name: str
    role: str
    contact: str | None = None


class KeyDate(BaseModel):
    label: str
    iso_date: str
    notes: str | None = None


class IntakeOutput(BaseModel):
    parties: list[Party]
    issue_type: str
    key_dates: list[KeyDate] = []
    claim_value: str | None = None
    jurisdiction: Jurisdiction
    urgency: Urgency
    conflicts_to_check: list[str] = []
    next_steps: list[str] = []
    summary: str


# ---------------------------------------------------------------------------
# 2. NDA Generator
# ---------------------------------------------------------------------------


class NDAType(StrEnum):
    ONE_WAY = "one_way"
    MUTUAL = "mutual"


class NDAInput(BaseModel):
    nda_type: NDAType
    disclosing_party: str
    receiving_party: str
    purpose: str
    duration_years: int = 3
    jurisdiction: Jurisdiction = Jurisdiction.SG
    governing_law_text: str | None = None
    effective_date: date | None = None


class NDAOutput(BaseModel):
    markdown: str
    redline_summary: list[str]
    customisations: list[str]


# ---------------------------------------------------------------------------
# 3. Letter of Demand
# ---------------------------------------------------------------------------


class DemandLetterInput(BaseModel):
    sender_name: str
    sender_address: str
    sender_contact: str
    recipient_name: str
    recipient_address: str
    description_of_obligation: str
    amount_owed: float
    currency: str = "SGD"
    deadline: date
    prejudice_basis: PrejudiceBasis = PrejudiceBasis.UNMARKED
    jurisdiction: Jurisdiction = Jurisdiction.SG
    reference_number: str | None = None
    facts: str | None = None


class DemandLetterOutput(BaseModel):
    markdown: str
    risk_flags: list[str]


# ---------------------------------------------------------------------------
# 4. Document Summary
# ---------------------------------------------------------------------------


class DocumentSummaryInput(BaseModel):
    document_text: str = Field(min_length=20)
    filename: str | None = None


class ContractSection(BaseModel):
    title: str
    bullets: list[str]


class DocumentSummaryOutput(BaseModel):
    parties: list[str]
    governing_law: str | None = None
    key_clauses: list[ContractSection]
    obligations: list[str]
    termination_triggers: list[str]
    red_flags: list[str]
    questions_for_counterparty: list[str]
    executive_summary: str


# ---------------------------------------------------------------------------
# 5. Deadline / Limitation Calculator
# ---------------------------------------------------------------------------


class DeadlineInput(BaseModel):
    cause_of_action: str
    jurisdiction: Jurisdiction = Jurisdiction.SG
    trigger_date: date


class ReviewMilestone(BaseModel):
    days_before_limitation: int
    iso_date: str
    label: str


class DeadlineOutput(BaseModel):
    cause_of_action: str
    jurisdiction: Jurisdiction
    trigger_date: date
    limitation_years: int | None
    limitation_date: date | None
    long_stop_date: date | None = None
    statutory_reference: str
    notes: str
    review_milestones: list[ReviewMilestone] = []
    ics_calendar: str | None = None


# ---------------------------------------------------------------------------
# 6. Billable Time Narrative
# ---------------------------------------------------------------------------


class TimeEntry(BaseModel):
    duration_hours: float
    raw_description: str
    matter_reference: str | None = None


class TimeNarrativeInput(BaseModel):
    entries: list[TimeEntry]
    voice: str = Field(default="formal", description="formal | concise | descriptive")


class NarratedEntry(BaseModel):
    duration_hours: float
    matter_reference: str | None = None
    narrative: str


class TimeNarrativeOutput(BaseModel):
    entries: list[NarratedEntry]


# ---------------------------------------------------------------------------
# 7. Conflict Check
# ---------------------------------------------------------------------------


class ExistingMatter(BaseModel):
    matter_id: str
    client: str
    parties: list[str] = []
    description: str | None = None
    closed: bool = False


class NewMatter(BaseModel):
    parties: list[str]
    related_entities: list[str] = []
    description: str | None = None


class ConflictCheckInput(BaseModel):
    existing: list[ExistingMatter]
    new_matter: NewMatter


class ConflictMatch(BaseModel):
    matter_id: str
    matched_entity: str
    candidate_entity: str
    match_type: str
    score: float


class ConflictCheckOutput(BaseModel):
    risk_score: float
    matches: list[ConflictMatch]
    recommended_next_steps: list[str]
    explanation: str
