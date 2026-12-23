from typing import Literal

from pydantic import BaseModel, Field


class Diagnosis(BaseModel):
    correctness: Literal["correct", "partially_correct", "incorrect", "uncertain"]
    misconception_id: Literal["NONE", "M01", "M02", "M03", "M04", "M05"]
    evidence: str = Field(description="Exact continuous quotation from the student's answer or an empty string")
    confidence: Literal["low", "medium", "high"]
    final_value: str = Field(description="Exact number stated as the final updated Q-value for M02, otherwise empty")
    feedback: str = Field(description="Short, supportive feedback or a single clarification question")
