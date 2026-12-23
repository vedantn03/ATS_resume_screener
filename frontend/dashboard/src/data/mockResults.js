// Centralised mock match results, keyed by job_id.
// Each record follows the agreed team JSON contract exactly:
// {
//   job_id, candidate_id, rank, overall_score,
//   scores: { skill, semantic, experience, education },   // null = unavailable, never zero
//   matched_skills, missing_skills,
//   evidence: [{ requirement, resume_text }],             // resume_text null = evidence unavailable
//   status, is_mock
// }
// Scores are supplied fixtures. The dashboard never recalculates or re-ranks them.
// Optional extensions used by the UI only: evaluated_at, warnings, simulated.

const r = (job_id, candidate_id, rank, overall_score, scores, matched_skills, missing_skills, evidence, status, evaluated_at, warnings = []) => ({
  job_id,
  candidate_id,
  rank,
  overall_score,
  scores,
  matched_skills,
  missing_skills,
  evidence,
  status,
  is_mock: true,
  evaluated_at,
  warnings
});

export const MOCK_RESULTS = {
  j_001: [
    r('j_001', 'c_007', 1, 92,
      { skill: 95, semantic: 88, experience: 96, education: 100 },
      ['Python', 'Django', 'SQL', 'REST APIs', 'Docker', 'Kubernetes', 'AWS', 'Celery'],
      [],
      [
        { requirement: 'Python', resume_text: 'Led Django microservices on Kubernetes with Celery task queues, written in Python.' },
        { requirement: 'Docker', resume_text: 'Containerised services with Docker for repeatable deployments.' },
        { requirement: 'SQL', resume_text: 'Designed REST APIs and PostgreSQL data models for payments.' }
      ],
      'shortlisted', '2026-12-18T10:02:00Z'),
    r('j_001', 'c_001', 2, 84,
      { skill: 85, semantic: 82, experience: 90, education: 100 },
      ['Python', 'Django', 'SQL', 'REST APIs', 'Docker', 'AWS', 'Redis'],
      ['Kubernetes', 'Celery'],
      [
        { requirement: 'Python', resume_text: 'Built REST APIs in Python and containerised deployments with Docker.' },
        { requirement: 'Django', resume_text: 'Owned Django services and PostgreSQL schemas for an order platform.' },
        { requirement: 'Redis', resume_text: null }
      ],
      'shortlisted', '2026-12-18T10:02:00Z'),
    r('j_001', 'c_006', 3, 58,
      { skill: 55, semantic: 62, experience: 40, education: null },
      ['Python', 'SQL', 'Docker'],
      ['Django', 'REST APIs'],
      [
        { requirement: 'Python', resume_text: 'Wrote internal tools in Python backed by SQL databases.' },
        { requirement: 'Django', resume_text: null }
      ],
      'new', '2026-12-18T10:02:00Z',
      ['Education details could not be confirmed from the resume — education score unavailable.']),
    r('j_001', 'c_003', 4, 52,
      { skill: 45, semantic: 60, experience: 72, education: 85 },
      ['Python', 'SQL'],
      ['Django', 'REST APIs', 'Docker'],
      [
        { requirement: 'Python', resume_text: 'Automated Excel reporting with Python and Pandas.' },
        { requirement: 'REST APIs', resume_text: null }
      ],
      'review', '2026-12-18T10:02:00Z'),
    r('j_001', 'c_008', 5, 38,
      { skill: 40, semantic: 45, experience: null, education: 90 },
      ['Python'],
      ['Django', 'SQL', 'REST APIs', 'Docker'],
      [
        { requirement: 'Python', resume_text: 'Completed training projects in Python scripting.' },
        { requirement: 'SQL', resume_text: null }
      ],
      'new', '2026-12-18T10:02:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.']),
    r('j_001', 'c_002', 6, 31,
      { skill: 20, semantic: 35, experience: 48, education: 95 },
      [],
      ['Python', 'Django', 'SQL', 'REST APIs', 'Docker'],
      [{ requirement: 'Python', resume_text: null }],
      'rejected', '2026-12-18T10:02:00Z'),
    r('j_001', 'c_005', 7, 29,
      { skill: 15, semantic: 30, experience: 55, education: 100 },
      [],
      ['Python', 'Django', 'SQL', 'REST APIs', 'Docker'],
      [{ requirement: 'Python', resume_text: null }],
      'new', '2026-12-18T10:02:00Z'),
    r('j_001', 'c_004', 8, 24,
      { skill: 10, semantic: 28, experience: null, education: 80 },
      [],
      ['Python', 'Django', 'SQL', 'REST APIs', 'Docker'],
      [{ requirement: 'Python', resume_text: null }],
      'rejected', '2026-12-18T10:02:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.'])
  ],

  j_002: [
    r('j_002', 'c_005', 1, 89,
      { skill: 92, semantic: 85, experience: 88, education: 100 },
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git', 'TypeScript', 'Redux'],
      [],
      [
        { requirement: 'React', resume_text: 'Delivered React/Redux features for a SaaS admin console.' },
        { requirement: 'JavaScript', resume_text: 'Implemented responsive UI with CSS and JavaScript.' },
        { requirement: 'TypeScript', resume_text: 'Typed shared component library modules in TypeScript.' }
      ],
      'shortlisted', '2026-12-20T09:40:00Z'),
    r('j_002', 'c_002', 2, 78,
      { skill: 80, semantic: 75, experience: 70, education: 90 },
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git', 'TypeScript'],
      ['Next.js', 'Jest'],
      [
        { requirement: 'React', resume_text: 'Shipped React dashboards and a shared component library.' },
        { requirement: 'Git', resume_text: 'Maintained branching and release flow in Git.' },
        { requirement: 'Jest', resume_text: null }
      ],
      'shortlisted', '2026-12-20T09:40:00Z'),
    r('j_002', 'c_001', 3, 46,
      { skill: 40, semantic: 52, experience: 84, education: 100 },
      [],
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
      [{ requirement: 'React', resume_text: null }],
      'review', '2026-12-20T09:40:00Z'),
    r('j_002', 'c_007', 4, 43,
      { skill: 25, semantic: 40, experience: 92, education: 100 },
      [],
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
      [{ requirement: 'React', resume_text: null }],
      'new', '2026-12-20T09:40:00Z'),
    r('j_002', 'c_008', 5, 41,
      { skill: 30, semantic: 42, experience: null, education: 95 },
      ['HTML', 'CSS'],
      ['JavaScript', 'React', 'Git'],
      [
        { requirement: 'HTML', resume_text: 'Built static training pages with HTML and CSS.' },
        { requirement: 'React', resume_text: null }
      ],
      'new', '2026-12-20T09:40:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.']),
    r('j_002', 'c_006', 6, 30,
      { skill: 12, semantic: 28, experience: 38, education: null },
      [],
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
      [{ requirement: 'React', resume_text: null }],
      'rejected', '2026-12-20T09:40:00Z',
      ['Education details could not be confirmed from the resume — education score unavailable.']),
    r('j_002', 'c_003', 7, 27,
      { skill: 8, semantic: 25, experience: 60, education: 90 },
      [],
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
      [{ requirement: 'React', resume_text: null }],
      'rejected', '2026-12-20T09:40:00Z'),
    r('j_002', 'c_004', 8, 22,
      { skill: 5, semantic: 20, experience: null, education: 75 },
      [],
      ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
      [{ requirement: 'React', resume_text: null }],
      'rejected', '2026-12-20T09:40:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.'])
  ],

  j_003: [
    r('j_003', 'c_003', 1, 94,
      { skill: 96, semantic: 90, experience: 95, education: 100 },
      ['SQL', 'Python', 'Excel', 'Statistics', 'Power BI', 'Pandas', 'ETL'],
      [],
      [
        { requirement: 'SQL', resume_text: 'Built Power BI dashboards and SQL models for merchandising teams.' },
        { requirement: 'Statistics', resume_text: 'M.Sc. in Statistics; applied significance testing to campaign analysis.' },
        { requirement: 'Power BI', resume_text: 'Maintained executive Power BI reporting for retail clients.' }
      ],
      'shortlisted', '2026-12-21T16:25:00Z'),
    r('j_003', 'c_007', 2, 61,
      { skill: 60, semantic: 65, experience: 90, education: 100 },
      ['SQL', 'Python'],
      ['Excel', 'Statistics', 'Power BI'],
      [
        { requirement: 'SQL', resume_text: 'Designed REST APIs and PostgreSQL data models for payments.' },
        { requirement: 'Excel', resume_text: null }
      ],
      'review', '2026-12-21T16:25:00Z'),
    r('j_003', 'c_001', 3, 59,
      { skill: 55, semantic: 58, experience: 85, education: 95 },
      ['SQL', 'Python'],
      ['Excel', 'Statistics', 'Power BI'],
      [
        { requirement: 'SQL', resume_text: 'Owned Django services and PostgreSQL schemas for an order platform.' },
        { requirement: 'Power BI', resume_text: null }
      ],
      'shortlisted', '2026-12-21T16:25:00Z'),
    r('j_003', 'c_006', 4, 48,
      { skill: 45, semantic: 50, experience: 35, education: null },
      ['SQL', 'Python'],
      ['Excel', 'Statistics', 'Power BI'],
      [
        { requirement: 'SQL', resume_text: 'Wrote internal tools in Python backed by SQL databases.' },
        { requirement: 'Excel', resume_text: null }
      ],
      'new', '2026-12-21T16:25:00Z',
      ['Education details could not be confirmed from the resume — education score unavailable.']),
    r('j_003', 'c_004', 5, 44,
      { skill: 48, semantic: 40, experience: null, education: 70 },
      ['Excel', 'SQL', 'Power BI'],
      ['Python', 'Statistics'],
      [
        { requirement: 'Excel', resume_text: 'Prepared Excel reports and basic Power BI views for finance.' },
        { requirement: 'Statistics', resume_text: null }
      ],
      'new', '2026-12-21T16:25:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.']),
    r('j_003', 'c_002', 6, 33,
      { skill: 25, semantic: 30, experience: 42, education: 90 },
      [],
      ['SQL', 'Python', 'Excel', 'Statistics', 'Power BI'],
      [{ requirement: 'SQL', resume_text: null }],
      'rejected', '2026-12-21T16:25:00Z'),
    r('j_003', 'c_008', 7, 31,
      { skill: 20, semantic: 35, experience: null, education: 85 },
      ['Python'],
      ['SQL', 'Excel', 'Statistics', 'Power BI'],
      [
        { requirement: 'Python', resume_text: 'Completed training projects in Python scripting.' },
        { requirement: 'SQL', resume_text: null }
      ],
      'new', '2026-12-21T16:25:00Z',
      ['No verifiable work experience was parsed from the resume — experience score unavailable.']),
    r('j_003', 'c_005', 8, 28,
      { skill: 15, semantic: 26, experience: 50, education: 100 },
      [],
      ['SQL', 'Python', 'Excel', 'Statistics', 'Power BI'],
      [{ requirement: 'SQL', resume_text: null }],
      'rejected', '2026-12-21T16:25:00Z')
  ]
};

// Fixture templates used ONLY when a recruiter runs "simulated matching" on a
// job they created themselves. These are clearly labelled simulated demo
// outputs — they are not AI predictions and never overwrite supplied results
// for the three seeded mock jobs.
export const SIMULATED_RESULT_POOL = [
  {
    overall_score: 88,
    scores: { skill: 90, semantic: 84, experience: 88, education: 100 },
    matched_skills: ['Python', 'SQL', 'REST APIs'],
    missing_skills: [],
    evidence: [{ requirement: 'Python', resume_text: 'Simulated evidence — demo fixture for recruiter-created jobs.' }],
    warnings: []
  },
  {
    overall_score: 71,
    scores: { skill: 74, semantic: 70, experience: 68, education: 95 },
    matched_skills: ['SQL', 'REST APIs'],
    missing_skills: ['Python'],
    evidence: [{ requirement: 'SQL', resume_text: 'Simulated evidence — demo fixture for recruiter-created jobs.' }],
    warnings: []
  },
  {
    overall_score: 64,
    scores: { skill: 60, semantic: 66, experience: 72, education: null },
    matched_skills: ['Python'],
    missing_skills: ['SQL', 'REST APIs'],
    evidence: [{ requirement: 'Python', resume_text: null }],
    warnings: ['Education details could not be confirmed from the resume — education score unavailable.']
  },
  {
    overall_score: 52,
    scores: { skill: 50, semantic: 55, experience: null, education: 90 },
    matched_skills: ['REST APIs'],
    missing_skills: ['Python', 'SQL'],
    evidence: [{ requirement: 'REST APIs', resume_text: null }],
    warnings: ['No verifiable work experience was parsed from the resume — experience score unavailable.']
  },
  {
    overall_score: 40,
    scores: { skill: 35, semantic: 44, experience: null, education: null },
    matched_skills: [],
    missing_skills: ['Python', 'SQL', 'REST APIs'],
    evidence: [{ requirement: 'Python', resume_text: null }],
    warnings: [
      'No verifiable work experience was parsed from the resume — experience score unavailable.',
      'Education details could not be confirmed from the resume — education score unavailable.'
    ]
  },
  {
    overall_score: 27,
    scores: { skill: 20, semantic: 32, experience: 30, education: 85 },
    matched_skills: [],
    missing_skills: ['Python', 'SQL', 'REST APIs'],
    evidence: [{ requirement: 'Python', resume_text: null }],
    warnings: []
  }
];
