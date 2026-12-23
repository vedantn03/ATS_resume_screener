// Backend statuses (backend/app/schemas/match.py):
// new | reviewed | shortlisted | rejected
const LABELS = {
  new: 'New',
  reviewed: 'Reviewed',
  shortlisted: 'Shortlisted',
  rejected: 'Rejected'
};

export default function StatusBadge({ status }) {
  const known = LABELS[status];
  const key = known ? status : 'new';
  return (
    <span className={`status-badge status-${key}`} title={known ? undefined : `Unknown status "${status}" received from the backend`}>
      {known || status || 'Unknown'}
    </span>
  );
}
