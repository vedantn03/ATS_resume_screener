// Centralised mock candidate profiles.
// Every candidate below is fictional. No real personal information is used.
// Profiles contain only the fields the recruiter dashboard needs to display:
// identity/contact fields and parsed resume facts provided by the mock backend.
// Sensitive resume content (full resume text, addresses, photos) is never stored.

export const MOCK_CANDIDATES = [
  {
    candidate_id: 'c_001',
    name: 'Ananya Deshpande',
    email: 'ananya.deshpande@example.com',
    experience_years: 6,
    education: 'B.Tech in Computer Science, fictional university (2018)',
    skills: ['Python', 'Django', 'SQL', 'Docker', 'REST APIs', 'AWS', 'Redis'],
    work_experience: [
      {
        title: 'Backend Engineer',
        company: 'Fictional Systems Pvt Ltd',
        duration: '2021 – Present',
        highlights: 'Owned Django services and PostgreSQL schemas for an order platform.'
      },
      {
        title: 'Software Engineer',
        company: 'Example Works Labs',
        duration: '2018 – 2021',
        highlights: 'Built REST APIs in Python and containerised deployments with Docker.'
      }
    ]
  },
  {
    candidate_id: 'c_002',
    name: 'Rohan Mehta',
    email: 'rohan.mehta@example.com',
    experience_years: 3,
    education: 'BCA, fictional institute (2021)',
    skills: ['JavaScript', 'React', 'HTML', 'CSS', 'Git', 'TypeScript'],
    work_experience: [
      {
        title: 'Frontend Developer',
        company: 'Fictional Studio Interactive',
        duration: '2022 – Present',
        highlights: 'Shipped React dashboards and a shared component library.'
      },
      {
        title: 'Web Developer (Intern)',
        company: 'Example Media House',
        duration: '2021 – 2022',
        highlights: 'Maintained marketing sites in HTML/CSS and JavaScript.'
      }
    ]
  },
  {
    candidate_id: 'c_003',
    name: 'Sneha Kulkarni',
    email: 'sneha.kulkarni@example.com',
    experience_years: 7,
    education: 'M.Sc. in Statistics, fictional university (2019)',
    skills: ['SQL', 'Python', 'Excel', 'Statistics', 'Power BI', 'Pandas', 'ETL'],
    work_experience: [
      {
        title: 'Senior Data Analyst',
        company: 'Fictional Retail Analytics',
        duration: '2020 – Present',
        highlights: 'Built Power BI dashboards and SQL models for merchandising teams.'
      },
      {
        title: 'Data Analyst',
        company: 'Example Insights Co.',
        duration: '2019 – 2020',
        highlights: 'Automated Excel reporting with Python and Pandas.'
      }
    ]
  },
  {
    candidate_id: 'c_004',
    name: 'Arjun Verma',
    email: 'arjun.verma@example.com',
    experience_years: 1,
    education: 'B.Com, fictional college (2024)',
    skills: ['Excel', 'SQL', 'Power BI'],
    work_experience: [
      {
        title: 'Junior Analyst',
        company: 'Fictional Ventures',
        duration: '2025 – Present',
        highlights: 'Prepared Excel reports and basic Power BI views for finance.'
      }
    ]
  },
  {
    candidate_id: 'c_005',
    name: 'Priya Nair',
    email: 'priya.nair@example.com',
    experience_years: 4,
    education: 'B.E. in Information Technology, fictional university (2021)',
    skills: ['JavaScript', 'React', 'TypeScript', 'Redux', 'CSS', 'Git'],
    work_experience: [
      {
        title: 'Frontend Engineer',
        company: 'Fictional Cloud Products',
        duration: '2022 – Present',
        highlights: 'Delivered React/Redux features for a SaaS admin console.'
      },
      {
        title: 'Associate Engineer',
        company: 'Example Softworks',
        duration: '2021 – 2022',
        highlights: 'Implemented responsive UI with CSS and JavaScript.'
      }
    ]
  },
  {
    candidate_id: 'c_006',
    name: 'Kabir Shah',
    email: 'kabir.shah@example.com',
    experience_years: 2,
    education: 'B.Tech in Electronics, fictional university (2023)',
    skills: ['Python', 'SQL', 'Docker'],
    work_experience: [
      {
        title: 'Software Engineer',
        company: 'Fictional Edge Systems',
        duration: '2024 – Present',
        highlights: 'Wrote internal tools in Python backed by SQL databases.'
      }
    ]
  },
  {
    candidate_id: 'c_007',
    name: 'Meera Iyer',
    email: 'meera.iyer@example.com',
    experience_years: 8,
    education: 'M.Tech in Computer Science, fictional university (2017)',
    skills: ['Python', 'Django', 'SQL', 'Docker', 'Kubernetes', 'AWS', 'Celery', 'REST APIs'],
    work_experience: [
      {
        title: 'Lead Backend Engineer',
        company: 'Fictional Scale Technologies',
        duration: '2020 – Present',
        highlights: 'Led Django microservices on Kubernetes with Celery task queues.'
      },
      {
        title: 'Senior Software Engineer',
        company: 'Example Platforms',
        duration: '2017 – 2020',
        highlights: 'Designed REST APIs and PostgreSQL data models for payments.'
      }
    ]
  },
  {
    candidate_id: 'c_008',
    name: 'Vikram Rao',
    email: 'vikram.rao@example.com',
    experience_years: 0,
    education: 'B.Sc. in Computer Science, fictional university (2026)',
    skills: ['Python', 'HTML', 'CSS'],
    work_experience: [
      {
        title: 'Trainee Developer',
        company: 'Fictional Launchpad Program',
        duration: '2026 (3 months)',
        highlights: 'Completed training projects in Python scripting.'
      }
    ]
  }
];

export const MOCK_CANDIDATE_BY_ID = MOCK_CANDIDATES.reduce((acc, candidate) => {
  acc[candidate.candidate_id] = candidate;
  return acc;
}, {});
