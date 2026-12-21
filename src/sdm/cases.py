"""Case store: the system's memory across news items (plan 2a, decisions.md section 8).

A case groups alerts by linked entity (supplier, site or lane ID). The first alert on an
entity opens a case and later alerts on any of its open entities update it. An alert that
touches several open cases merges them into the oldest one. A recovery item closes a case
when it covers all of the case's open entities; a recovery on only some of them takes those
out of the case, which stays open and is marked partly recovered.
"""
from datetime import date
from typing import ClassVar, Literal

from pydantic import BaseModel, Field, model_serializer


class _Compact(BaseModel):
    """Leaves the fields named in OPTIONAL out of the output while they are empty, so runs
    without merges or partial recoveries write the same cases.json as before they existed."""

    OPTIONAL: ClassVar[tuple[str, ...]] = ()

    @model_serializer(mode="wrap")
    def _drop_empty(self, handler):
        return {k: v for k, v in handler(self).items() if v or k not in self.OPTIONAL}


class CaseEvent(_Compact):
    OPTIONAL: ClassVar[tuple[str, ...]] = ("entity_ids", "case_ids")

    date: date
    item_id: str
    action: Literal["opened", "updated", "merged", "partly_recovered", "closed"]
    severity: int | None = None
    stage: str | None = None
    entity_ids: list[str] = Field(default_factory=list, description="partly_recovered: the recovered entities.")
    case_ids: list[str] = Field(default_factory=list, description="merged: the other cases of the merge.")


class Case(_Compact):
    OPTIONAL: ClassVar[tuple[str, ...]] = ("merged_into", "merged_case_ids", "recovered_entity_ids")

    case_id: str
    entity_ids: list[str] = Field(description="Entities still affected. An alert on any of them updates the case.")
    status: Literal["open", "closed", "merged"] = "open"
    opened: date
    updated: date
    closed: date | None = None
    severity: int = Field(description="Severity of the latest alert.")
    peak_severity: int
    stage: str
    alert_ids: list[str] = Field(default_factory=list)
    history: list[CaseEvent] = Field(default_factory=list)
    merged_into: str | None = Field(default=None, description="Set when this case was merged into an older one.")
    merged_case_ids: list[str] = Field(default_factory=list, description="Younger cases merged into this one.")
    recovered_entity_ids: list[str] = Field(
        default_factory=list, description="Entities a recovery item took out while the case stayed open.")

    @property
    def partly_recovered(self) -> bool:
        return self.status == "open" and bool(self.recovered_entity_ids)


class CaseStore(BaseModel):
    cases: list[Case] = Field(default_factory=list)

    def open_cases_for(self, entity_ids: set[str]) -> list[Case]:
        """Open cases sharing at least one entity, oldest first."""
        return [c for c in self.cases if c.status == "open" and set(c.entity_ids) & entity_ids]

    def on_alert(self, alert_id: str, item_id: str, day: date, entity_ids: set[str],
                 severity: int, stage: str) -> tuple[Case, str]:
        """Attach an alert to the oldest matching open case, or open a new one. If the alert
        matches more than one open case, the younger ones are merged into the oldest first.
        Returns the case and the action ("opened" or "updated")."""
        if not entity_ids:
            raise ValueError("An alert needs at least one linked entity.")
        matches = self.open_cases_for(entity_ids)
        if matches:
            case = matches[0]
            for other in matches[1:]:
                _merge(case, other, item_id, day)
            case.entity_ids = sorted(set(case.entity_ids) | entity_ids)
            case.recovered_entity_ids = sorted(set(case.recovered_entity_ids) - entity_ids)
            case.severity, case.stage, case.updated = severity, stage, day
            case.peak_severity = max(case.peak_severity, severity)
            action = "updated"
        else:
            case = Case(case_id=f"CASE-{len(self.cases) + 1:03d}", entity_ids=sorted(entity_ids),
                        opened=day, updated=day, severity=severity, peak_severity=severity, stage=stage)
            self.cases.append(case)
            action = "opened"
        case.alert_ids.append(alert_id)
        case.history.append(CaseEvent(date=day, item_id=item_id, action=action, severity=severity, stage=stage))
        return case, action

    def on_recovery(self, item_id: str, day: date, entity_ids: set[str]) -> list[Case]:
        """Close every open case whose open entities the recovery item covers in full. A case it
        covers only in part loses the recovered entities and stays open. Returns the closed cases."""
        closed = []
        for case in self.open_cases_for(entity_ids):
            recovered = sorted(set(case.entity_ids) & entity_ids)
            remaining = sorted(set(case.entity_ids) - entity_ids)
            case.updated = day
            if remaining:
                case.entity_ids = remaining
                case.recovered_entity_ids = sorted(set(case.recovered_entity_ids) | set(recovered))
                case.history.append(CaseEvent(date=day, item_id=item_id, action="partly_recovered",
                                              stage="recovery", entity_ids=recovered))
            else:
                case.status, case.closed, case.stage = "closed", day, "recovery"
                case.history.append(CaseEvent(date=day, item_id=item_id, action="closed", stage="recovery"))
                closed.append(case)
        return closed


def _merge(case: Case, other: Case, item_id: str, day: date) -> None:
    """Fold the open case other into the older case: its entities, alerts and peak severity."""
    case.entity_ids = sorted(set(case.entity_ids) | set(other.entity_ids))
    case.recovered_entity_ids = sorted((set(case.recovered_entity_ids) | set(other.recovered_entity_ids))
                                       - set(case.entity_ids))
    case.alert_ids += [a for a in other.alert_ids if a not in case.alert_ids]
    case.merged_case_ids += [other.case_id, *other.merged_case_ids]
    case.peak_severity = max(case.peak_severity, other.peak_severity)
    case.opened = min(case.opened, other.opened)
    case.history.append(CaseEvent(date=day, item_id=item_id, action="merged", case_ids=[other.case_id]))
    other.status, other.merged_into, other.updated = "merged", case.case_id, day
    other.history.append(CaseEvent(date=day, item_id=item_id, action="merged", case_ids=[case.case_id]))
