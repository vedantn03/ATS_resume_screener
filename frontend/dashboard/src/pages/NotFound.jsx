import EmptyState from '../components/EmptyState.jsx';
import { useNavigate } from 'react-router-dom';

export default function NotFound() {
  const navigate = useNavigate();
  return (
    <main className="page">
      <div className="card">
        <EmptyState
          icon="route"
          title="Page not found"
          description="The screen you requested does not exist in this workspace."
          actions={[
            { label: 'Back to overview', variant: 'primary', onClick: () => navigate('/') }
          ]}
        />
      </div>
    </main>
  );
}
