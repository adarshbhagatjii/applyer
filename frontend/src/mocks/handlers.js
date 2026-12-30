import { http, HttpResponse } from 'msw'

const baseUrl = 'http://localhost:8000'

const profile = {
  full_name: 'Ada Lovelace',
  email: 'ada@example.com',
  phone: '+1 555 0100',
  location: 'Remote',
  summary: 'Frontend engineer building accessible products.',
  technical_skills: ['React', 'JavaScript', 'CSS'],
  soft_skills: ['Communication'],
  languages: ['English'],
  work_experience: [],
  education: [],
  projects: [],
}

export const application = {
  thread_id: 'demo-thread',
  status: 'awaiting_approval',
  job_info: {
    company: 'Northstar Labs',
    job_title: 'Senior Frontend Engineer',
    location: 'Remote',
    hr_emails: ['hiring@northstar.example'],
    required_skills: ['React', 'Accessibility', 'JavaScript'],
    experience_required: '5+ years',
    application_instructions: 'Include the requisition code FE-204.',
    job_description: 'Build accessible, polished user interfaces.',
    missing_fields: [],
  },
  draft_email: {
    subject: 'Application: Senior Frontend Engineer',
    body: 'Hello,\n\nI am interested in the Senior Frontend Engineer role.',
  },
  evaluation: {
    overall_score: 8.4,
    verdict: 'good',
    relevance: { score: 8.5, reasoning: 'Relevant experience is clear.', suggestions: [] },
    personalization: { score: 8.2, reasoning: 'Tailored to the role.', suggestions: [] },
    accuracy: { score: 9, reasoning: 'Claims are grounded.', suggestions: [] },
    tone: { score: 8.7, reasoning: 'Professional and respectful.', suggestions: [] },
    clarity: { score: 8.3, reasoning: 'Readable and concise.', suggestions: [] },
    instruction_compliance: { score: 8.1, reasoning: 'Instructions are addressed.', suggestions: [] },
  },
  can_approve: true,
  errors: [],
  send_result: null,
  sender_email: 'ada@gmail.com',
}

const sharedJob = {
  id: 1,
  title: 'Senior Frontend Engineer',
  company: 'Northstar Labs',
  location: 'Remote',
  work_mode: 'remote',
  employment_type: 'Full-time',
  experience: '5+ years',
  salary: null,
  skills: ['React', 'Accessibility', 'JavaScript'],
  requirements: ['Experience building accessible interfaces'],
  responsibilities: ['Build user interfaces'],
  description: 'Build accessible, polished user interfaces.',
  recipient_email: 'hiring@northstar.example',
  apply_link: null,
  deadline: null,
  status: 'active',
  created_at: new Date().toISOString(),
  applied: false,
}

const userSettings = {
  dry_run: true,
  free_llm: false,
  rapid_ocr: false,
  llm_provider: 'groq',
  model_name: 'openai/gpt-oss-120b',
  vision_model_name: 'qwen/qwen3.8-27b',
  temperature: 0.2,
  api_key_saved: false,
  api_key_last4: null,
  saved_api_keys: {},
  gmail_connected: true,
  allow_live_send: false,
  effective_dry_run: true,
}

export const handlers = [
  http.get(`${baseUrl}/health`, () =>
    HttpResponse.json({
      status: 'ok',
      version: '1.0.0',
      llm_provider: 'mock',
      database_connected: true,
      timestamp: new Date().toISOString(),
    }),
  ),
  http.get(`${baseUrl}/health/detailed`, () =>
    HttpResponse.json({
      status: 'ok',
      configuration: {
        dry_run: true,
        max_emails_per_day: 20,
      },
      components: {
        database: { connected: true },
        llm: { valid: true },
        email: { valid: true },
      },
    }),
  ),
  http.get(`${baseUrl}/profile`, () => HttpResponse.json({ profile })),
  http.get(`${baseUrl}/settings`, () => HttpResponse.json(userSettings)),
  http.put(`${baseUrl}/settings`, async ({ request }) => {
    Object.assign(userSettings, await request.json())
    userSettings.effective_dry_run = userSettings.dry_run || !userSettings.allow_live_send
    return HttpResponse.json(userSettings)
  }),
  http.put(`${baseUrl}/settings/api-key`, async ({ request }) => {
    const { api_key: apiKey } = await request.json()
    userSettings.api_key_saved = true
    userSettings.api_key_last4 = apiKey.slice(-4)
    userSettings.saved_api_keys[userSettings.llm_provider] = apiKey.slice(-4)
    return HttpResponse.json({
      provider: userSettings.llm_provider,
      api_key_last4: apiKey.slice(-4),
    })
  }),
  http.delete(`${baseUrl}/settings/api-key/:provider`, ({ params }) => {
    delete userSettings.saved_api_keys[params.provider]
    userSettings.api_key_saved = false
    userSettings.api_key_last4 = null
    return new HttpResponse(null, { status: 204 })
  }),
  http.post(`${baseUrl}/settings/test-llm`, () =>
    HttpResponse.json({ valid: true, message: 'LLM connection successful.' }),
  ),
  http.get(`${baseUrl}/explore`, () =>
    HttpResponse.json({ jobs: [sharedJob], total: 1, limit: 12, offset: 0 }),
  ),
  http.get(`${baseUrl}/explore/1`, () => HttpResponse.json(sharedJob)),
  http.post(`${baseUrl}/explore/1/apply`, () =>
    HttpResponse.json({
      thread_id: 'demo-thread',
      status: 'awaiting_approval',
      message: 'Application workflow started',
      applied: true,
    }),
  ),
  http.post(`${baseUrl}/explore/1/report`, () =>
    HttpResponse.json({ reported: true, reports: 1, status: 'active' }),
  ),
  http.get(`${baseUrl}/email/status`, () =>
    HttpResponse.json({ connected: true, email: 'ada@gmail.com' }),
  ),
  http.post(`${baseUrl}/email/connect`, () =>
    HttpResponse.json({ authorization_url: 'https://accounts.google.com/mock-oauth' }),
  ),
  http.post(`${baseUrl}/email/callback`, async ({ request }) => {
    const payload = await request.json()
    if (payload.error) {
      return HttpResponse.json({ detail: 'Gmail authorization was denied.' }, { status: 400 })
    }
    return HttpResponse.json({ connected: true, email: 'ada@gmail.com' })
  }),
  http.delete(`${baseUrl}/email/disconnect`, () =>
    HttpResponse.json({ connected: false, email: null }),
  ),
  http.put(`${baseUrl}/profile`, async ({ request }) => {
    const updates = await request.json()
    return HttpResponse.json({ profile: { ...profile, ...updates } })
  }),
  http.post(`${baseUrl}/profile/resume`, () =>
    HttpResponse.json({ success: true, profile_id: 'ada@example.com', parsed_profile: profile }),
  ),
  http.post(`${baseUrl}/apply/text`, () =>
    HttpResponse.json({
      thread_id: 'demo-thread',
      status: 'awaiting_approval',
      extracted_job: application.job_info,
      message: 'Application workflow started',
    }),
  ),
  http.post(`${baseUrl}/apply/image`, () =>
    HttpResponse.json({
      thread_id: 'demo-thread',
      status: 'awaiting_approval',
      extracted_job: application.job_info,
      message: 'Application workflow started',
    }),
  ),
  http.get(`${baseUrl}/apply/demo-thread`, () => HttpResponse.json(application)),
  http.post(`${baseUrl}/apply/demo-thread/approve`, async ({ request }) => {
    const payload = await request.json()
    return HttpResponse.json({
      thread_id: 'demo-thread',
      action_taken: payload.action,
      status: payload.action === 'reject' ? 'rejected' : 'dry_run_sent',
      message: 'Application action completed',
      send_result: { success: true, dry_run: true },
    })
  }),
  http.get(`${baseUrl}/apply`, () =>
    HttpResponse.json([
      {
        id: 1,
        thread_id: 'demo-thread',
        company: 'Northstar Labs',
        job_title: 'Senior Frontend Engineer',
        hr_email: 'hiring@northstar.example',
        status: 'awaiting_approval',
        overall_score: 8.4,
        was_sent: false,
        created_at: new Date().toISOString(),
      },
    ]),
  ),
]
