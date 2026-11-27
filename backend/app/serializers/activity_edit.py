from pydantic import Field

from app.serializers.activity_planning import PlanningInput


class ActivityEdit(PlanningInput):
    expected_version: int = Field(gt=0, strict=True)
