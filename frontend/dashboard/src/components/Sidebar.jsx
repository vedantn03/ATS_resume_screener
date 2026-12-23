import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Briefcase,
  ListOrdered,
  Scale,
  FileText
} from 'lucide-react';
import { useStore } from '../hooks/useStore';
import { BadgeCheck } from 'lucide-react';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/jobs', label: 'Jobs', icon: Briefcase },
  { to: '/candidates', label: 'Ranked Candidates', icon: ListOrdered },
  { to: '/compare', label: 'Candidate Comparison', icon: Scale },
  { to: '/reports', label: 'Reports', icon: FileText }
];

export default function Sidebar() {
  const { jobs, candidates, compareIds } = useStore();

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">TL</div>
        <div>
          <div className="brand-name">TalentLens</div>
          <div className="brand-sub">Recruiter workspace</div>
        </div>
      </div>

      <div className="sidebar-section-label">Screening</div>
      <nav className="sidebar-nav">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={({ isActive }) => `sidebar-link${isActive ? ' active' : ''}`}>
            <Icon size={17} />
            <span>{label}</span>
            {to === '/jobs' && jobs.length > 0 && <span className="nav-badge">{jobs.length}</span>}
            {to === '/candidates' && candidates.length > 0 && <span className="nav-badge">{candidates.length}</span>}
            {to === '/compare' && compareIds.length > 0 && <span className="nav-badge">{compareIds.length}</span>}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span className="mock-pill">
          <BadgeCheck size={13} /> Live backend data
        </span>
        <div className="sidebar-profile">
          <div className="avatar">RS</div>
          <div>
            <strong>R. Sharma</strong>
            <span>Recruiter · Demo workspace</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
