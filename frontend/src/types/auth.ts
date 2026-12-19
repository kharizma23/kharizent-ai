export type UserRole = 'student' | 'placement_officer' | 'admin';

export interface UserPublic {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  onboarding_completed: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenPairResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in_seconds: number;
  user: UserPublic;
}

export type LearningPreference =
  | 'hands_on'
  | 'structured_theory'
  | 'project_first'
  | 'balanced';

export interface StudentProfile {
  user_id: string;
  email: string;
  full_name: string;
  country: string;
  institution: string;
  institution_is_custom: boolean;
  degree: string;
  branch_or_major: string;
  academic_status: string;
  graduation_year: number | null;
  target_role_slug: string;
  career_interests: string[];
  self_reported_skills: string[];
  custom_skills: string[];
  weekly_learning_hours: number;
  learning_preference: LearningPreference;
  ai_processing_consent: boolean;
  onboarding_completed: boolean;
  created_at: string;
  updated_at: string;
}

export interface OnboardingPayload {
  country: string;
  institution: string;
  institution_is_custom: boolean;
  degree: string;
  branch_or_major: string;
  academic_status: string;
  graduation_year: number;
  target_role_slug: string;
  career_interests: string[];
  self_reported_skills: string[];
  custom_skills: string[];
  weekly_learning_hours: number;
  learning_preference: LearningPreference;
  ai_processing_consent: boolean;
}

export interface AuthenticatedDashboardState {
  user_id: string;
  full_name: string;
  onboarding_completed: boolean;
  target_role_slug: string;
  claimed_skills_count: number;
  verified_skills_count: number;
  resumes_count: number;
  assessments_completed: number;
  interviews_completed: number;
  has_sufficient_evidence: boolean;
  empty_state_guidance: string[];
}
