import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom';
import Sidebar from './components/Sidebar.jsx';
import Navbar from './components/Navbar.jsx';
import MockBanner from './components/MockBanner.jsx';
import { ToastProvider } from './components/Toast.jsx';
import { StoreProvider } from './hooks/useStore.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Jobs from './pages/Jobs.jsx';
import Leaderboard from './pages/Leaderboard.jsx';
import CandidateDetails from './pages/CandidateDetails.jsx';
import Comparison from './pages/Comparison.jsx';
import Reports from './pages/Reports.jsx';
import NotFound from './pages/NotFound.jsx';

const PAGE_META = [
  { prefix: '/', title: 'Overview', crumb: 'Dashboard / Overview' },
  { prefix: '/jobs', title: 'Jobs', crumb: 'Screening / Jobs' },
  { prefix: '/candidates', title: 'Ranked Candidates', crumb: 'Screening / Ranked candidates' },
  { prefix: '/candidate', title: 'Candidate Details', crumb: 'Screening / Candidate details' },
  { prefix: '/compare', title: 'Candidate Comparison', crumb: 'Screening / Comparison' },
  { prefix: '/reports', title: 'Reports', crumb: 'Screening / Reports' }
];

function Shell() {
  const location = useLocation();
  const meta =
    PAGE_META.slice().reverse().find((entry) => location.pathname === entry.prefix || location.pathname.startsWith(`${entry.prefix}/`)) ||
    PAGE_META[0];

  return (
    <div className="app-shell">
      <Sidebar />
      <div className="app-main">
        <Navbar title={meta.title} crumb={meta.crumb} />
        <MockBanner />
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/jobs" element={<Jobs />} />
          <Route path="/candidates" element={<Leaderboard />} />
          <Route path="/candidate/:jobId/:candidateId" element={<CandidateDetails />} />
          <Route path="/compare" element={<Comparison />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <StoreProvider>
        <BrowserRouter>
          <Shell />
        </BrowserRouter>
      </StoreProvider>
    </ToastProvider>
  );
}
