from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

LearningPreference = Literal["hands_on", "structured_theory", "project_first", "balanced"]


class OnboardingRequest(BaseModel):
    """Guided student onboarding form payload (additive & backward-compatible)."""

    country: str = Field(default="India", min_length=2, max_length=80)
    institution: str = Field(min_length=2, max_length=160)
    institution_is_custom: bool = False
    degree: str = Field(min_length=2, max_length=120)
    branch_or_major: str = Field(min_length=2, max_length=120)
    academic_status: str = Field(default="4th / Final Year Student", min_length=2, max_length=80)
    graduation_year: int = Field(ge=2015, le=2035)
    target_role_slug: str = Field(min_length=2, max_length=80)
    career_interests: List[str] = Field(default_factory=list, max_length=12)
    self_reported_skills: List[str] = Field(default_factory=list, max_length=40)
    custom_skills: List[str] = Field(default_factory=list, max_length=30)
    weekly_learning_hours: int = Field(ge=1, le=80)
    learning_preference: LearningPreference = "balanced"
    ai_processing_consent: bool = False

    @model_validator(mode="after")
    def require_at_least_one_skill(self) -> "OnboardingRequest":
        has_norm = any(s.strip() for s in self.self_reported_skills)
        has_custom = any(s.strip() for s in self.custom_skills)
        if not (has_norm or has_custom):
            raise ValueError("Select or enter at least one baseline skill.")
        return self


class ProfileUpdateRequest(BaseModel):
    """Partial profile update payload."""

    country: Optional[str] = Field(default=None, min_length=2, max_length=80)
    institution: Optional[str] = Field(default=None, min_length=2, max_length=160)
    institution_is_custom: Optional[bool] = None
    degree: Optional[str] = Field(default=None, min_length=2, max_length=120)
    branch_or_major: Optional[str] = Field(default=None, min_length=2, max_length=120)
    academic_status: Optional[str] = Field(default=None, min_length=2, max_length=80)
    graduation_year: Optional[int] = Field(default=None, ge=2015, le=2035)
    target_role_slug: Optional[str] = Field(default=None, min_length=2, max_length=80)
    career_interests: Optional[List[str]] = Field(default=None, max_length=12)
    self_reported_skills: Optional[List[str]] = Field(default=None, max_length=40)
    custom_skills: Optional[List[str]] = Field(default=None, max_length=30)
    weekly_learning_hours: Optional[int] = Field(default=None, ge=1, le=80)
    learning_preference: Optional[LearningPreference] = None
    ai_processing_consent: Optional[bool] = None


class StudentProfileResponse(BaseModel):
    """Persisted student onboarding and Twin preference record."""

    user_id: str
    email: str
    full_name: str
    country: str = "India"
    institution: str = ""
    institution_is_custom: bool = False
    degree: str = ""
    branch_or_major: str = ""
    academic_status: str = ""
    graduation_year: Optional[int] = None
    target_role_slug: str = ""
    career_interests: List[str] = Field(default_factory=list)
    self_reported_skills: List[str] = Field(default_factory=list)
    custom_skills: List[str] = Field(default_factory=list)
    weekly_learning_hours: int = 8
    learning_preference: LearningPreference = "balanced"
    ai_processing_consent: bool = False
    onboarding_completed: bool = False
    created_at: str
    updated_at: str


class AuthenticatedDashboardState(BaseModel):
    """
    Real authenticated dashboard state for the signed-in user.
    Explicitly reports empty states when real assessments/evidence are absent.
    """

    user_id: str
    full_name: str
    onboarding_completed: bool
    target_role_slug: str
    claimed_skills_count: int
    verified_skills_count: int
    resumes_count: int
    assessments_completed: int
    interviews_completed: int
    has_sufficient_evidence: bool
    empty_state_guidance: List[str]
