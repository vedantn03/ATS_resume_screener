import { Database } from 'lucide-react';

// Persistent context strip: data provenance only, no fictional claims.
// Individual result rows carry the backend's own is_mock flag, and the
// leaderboard surfaces it whenever the backend matcher marks results as mock.
export default function MockBanner() {
  return (
    <div className="mock-banner" role="note">
      <Database size={15} />
      <span>
        Connected to the team FastAPI backend — jobs, candidates and match results are read live from the database.
        Scores and rankings come from the backend matching pipeline; unavailable scores display as N/A.
      </span>
    </div>
  );
}
