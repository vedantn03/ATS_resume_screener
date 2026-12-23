// Centralised mock job postings.
// All data is fictional and exists only to develop the Member 2 dashboard
// before Member 4's backend is available.

export const MOCK_JOBS = [
  {
    job_id: 'j_001',
    title: 'Senior Python Backend Developer',
    description:
      'Design and build maintainable backend services for our fictional logistics platform "Fleetly". You will own REST APIs, data models and integrations with partner systems, and collaborate with the product team on shipping features end to end.',
    required_skills: ['Python', 'Django', 'SQL', 'REST APIs', 'Docker'],
    preferred_skills: ['AWS', 'Redis', 'Kubernetes', 'Celery'],
    min_experience_years: 4,
    required_education: 'B.Tech / B.E. in Computer Science or equivalent',
    department: 'Engineering',
    location: 'Pune (Hybrid)',
    status: 'active',
    created_at: '2026-11-18T09:24:00Z'
  },
  {
    job_id: 'j_002',
    title: 'Frontend Engineer — React',
    description:
      'Build the recruiter-facing web console for our fictional HR analytics suite "Talently". You will implement accessible React interfaces, integrate REST endpoints and keep our component library consistent across products.',
    required_skills: ['JavaScript', 'React', 'HTML', 'CSS', 'Git'],
    preferred_skills: ['TypeScript', 'Next.js', 'Jest', 'Redux'],
    min_experience_years: 2,
    required_education: "Bachelor's degree in any discipline",
    department: 'Engineering',
    location: 'Remote (India)',
    status: 'active',
    created_at: '2026-12-02T14:10:00Z'
  },
  {
    job_id: 'j_003',
    title: 'Data Analyst',
    description:
      'Support our fictional e-commerce client "Shopverse" with reporting and analysis. You will build SQL models, maintain dashboards and present findings that guide merchandising and marketing decisions.',
    required_skills: ['SQL', 'Python', 'Excel', 'Statistics', 'Power BI'],
    preferred_skills: ['R', 'ETL', 'Tableau', 'Pandas'],
    min_experience_years: 1,
    required_education: "Bachelor's degree in a quantitative field",
    department: 'Analytics',
    location: 'Mumbai (On-site)',
    status: 'active',
    created_at: '2026-12-15T11:45:00Z'
  }
];
