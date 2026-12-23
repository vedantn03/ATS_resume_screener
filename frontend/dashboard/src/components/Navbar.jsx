import { useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, Search } from 'lucide-react';
import { useStore } from '../hooks/useStore';

function formatWhen(iso) {
  try {
    return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return '';
  }
}

export default function Navbar({ title, crumb }) {
  const navigate = useNavigate();
  const { resultsCache, candidates } = useStore();
  const [showNotifications, setShowNotifications] = useState(false);
  const [query, setQuery] = useState('');
  const inputRef = useRef(null);

  const notifications = useMemo(() => {
    const rows = [];
    Object.entries(resultsCache).forEach(([jobId, entry]) => {
      entry.data?.forEach?.((result) => {
        if (result.status === 'shortlisted' || result.status === 'rejected') {
          const candidate = candidates.find((c) => c.candidate_id === result.candidate_id);
          rows.push({
            id: `${jobId}:${result.candidate_id}`,
            text: `${candidate?.name || result.candidate_id} was ${result.status} for job ${jobId}.`,
            when: result.evaluated_at
          });
        }
      });
    });
    return rows.slice(0, 6);
  }, [resultsCache, candidates]);

  function submitSearch(event) {
    event.preventDefault();
    const trimmed = query.trim();
    navigate(`/candidates${trimmed ? `?q=${encodeURIComponent(trimmed)}` : ''}`);
    inputRef.current?.blur();
  }

  return (
    <header className="navbar">
      <div>
        <div className="navbar-title">{title}</div>
        <div className="navbar-crumb">{crumb}</div>
      </div>

      <form className="navbar-search" onSubmit={submitSearch} role="search">
        <Search size={15} color="#7a8299" />
        <input
          ref={inputRef}
          type="search"
          placeholder="Search candidates by name or email…"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          aria-label="Search candidates"
        />
      </form>

      <div style={{ position: 'relative' }}>
        <button
          type="button"
          className="icon-button"
          aria-label={`Notifications (${notifications.length})`}
          onClick={() => setShowNotifications((value) => !value)}
        >
          <Bell size={17} />
          {notifications.length > 0 && <span className="notification-dot" />}
        </button>
        {showNotifications && (
          <div className="popover">
            <h4>Recent recruiter activity</h4>
            {notifications.length === 0 ? (
              <div className="notification-item">
                <span>No shortlist or reject activity recorded yet.</span>
              </div>
            ) : (
              notifications.map((item) => (
                <div key={item.id} className="notification-item">
                  <span>
                    {item.text}
                    <time>{formatWhen(item.when)}</time>
                  </span>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      <div className="navbar-profile-chip">
        <div className="avatar">RS</div>
        <span>R. Sharma</span>
      </div>
    </header>
  );
}
