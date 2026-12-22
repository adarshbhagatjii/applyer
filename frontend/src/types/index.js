/**
 * @typedef {{full_name?: string, email?: string, phone?: string, location?: string,
 * linkedin_url?: string, github_url?: string, portfolio_url?: string, summary?: string,
 * technical_skills?: string[], soft_skills?: string[], languages?: string[],
 * work_experience?: WorkExperience[], education?: Education[], projects?: Project[],
 * certifications?: Certification[], publications?: string[], awards?: string[],
 * volunteer_work?: string[], resume_file_path?: string, parsed_at?: string}} UserProfile
 */

/** @typedef {{company?: string, position?: string, location?: string, start_date?: string,
 * end_date?: string, is_current?: boolean, description?: string, achievements?: string[],
 * technologies?: string[]}} WorkExperience */

/** @typedef {{institution?: string, degree?: string, field_of_study?: string,
 * start_date?: string, end_date?: string, gpa?: string, honors?: string[]}} Education */

/** @typedef {{name?: string, description?: string, technologies?: string[],
 * url?: string, start_date?: string, end_date?: string}} Project */

/** @typedef {{name?: string, issuing_organization?: string, issue_date?: string,
 * expiry_date?: string, credential_id?: string, credential_url?: string}} Certification */

/** @typedef {{success?: boolean, profile_id?: string, parsed_profile?: UserProfile,
 * warnings?: string[], message?: string}} ResumeUploadResponse */

/** @typedef {{profile?: UserProfile, last_updated?: string}} ProfileResponse */

/**
 * @typedef {{hr_emails?: string[], company_email_domain?: string, job_title?: string,
 * company?: string, location?: string, job_description?: string,
 * required_skills?: string[], preferred_skills?: string[], experience_required?: string,
 * education_required?: string, application_instructions?: string,
 * application_deadline?: string, job_code?: string, salary_range?: string,
 * job_type?: string, confidence_score?: number, missing_fields?: string[],
 * extraction_method?: string}} JobInfo
 */

/** @typedef {{score?: number, reasoning?: string, suggestions?: string[]}} ScoreDimension */

/** @typedef {{relevance?: ScoreDimension, personalization?: ScoreDimension,
 * accuracy?: ScoreDimension, tone?: ScoreDimension, clarity?: ScoreDimension,
 * instruction_compliance?: ScoreDimension, overall_score?: number,
 * pass_threshold?: boolean, verdict?: string, strengths?: string[],
 * weaknesses?: string[], critical_issues?: string[], should_iterate?: boolean,
 * iteration_priority?: string, evaluation_model?: string,
 * threshold_used?: number}} EmailEvaluation */

/** @typedef {{subject?: string, body?: string, tone?: string,
 * personalization_elements?: string[], highlighted_skills?: string[],
 * includes_instructions?: boolean, word_count?: number}} EmailDraft */

/** @typedef {{success?: boolean, message_id?: string, sent_at?: string,
 * dry_run?: boolean, error_message?: string, smtp_response?: string,
 * retry_count?: number}} EmailSendResult */

/**
 * @typedef {{thread_id?: string, status?: string, job_info?: JobInfo,
 * extracted_job?: JobInfo, draft_email?: EmailDraft, cover_letter?: unknown,
 * evaluation?: EmailEvaluation, iteration_count?: number, max_iterations?: number,
 * awaiting_approval?: boolean, can_approve?: boolean, send_result?: EmailSendResult,
 * needs_manual_review?: boolean, errors?: string[], warnings?: string[],
 * created_at?: string, updated_at?: string}} ApplicationStatus
 */

/** @typedef {{thread_id?: string, status?: string, extracted_job?: JobInfo,
 * warnings?: string[], needs_manual_review?: boolean,
 * message?: string}} ApplicationStartResponse */

/** @typedef {{id?: number, thread_id?: string, company?: string, job_title?: string,
 * hr_email?: string, status?: string, overall_score?: number, was_sent?: boolean,
 * sent_at?: string, created_at?: string}} ApplicationHistoryItem */

/** @typedef {{thread_id?: string, action_taken?: string, status?: string,
 * message?: string, send_result?: EmailSendResult}} ApprovalResponse */

/** @typedef {{status?: string, version?: string, llm_provider?: string,
 * database_connected?: boolean, timestamp?: string}} HealthResponse */

/** @typedef {{status?: string, version?: string, timestamp?: string,
 * components?: {database?: {connected?: boolean, error?: string},
 * llm?: Record<string, unknown>, email?: Record<string, unknown>},
 * configuration?: {dry_run?: boolean, auto_send?: boolean,
 * max_emails_per_day?: number, min_evaluation_score?: number,
 * max_correction_iterations?: number}} DetailedHealthResponse */
