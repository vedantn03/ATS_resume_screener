import { FlaskConical } from 'lucide-react';

export default function MockBanner() {
  return (
    <div className="mock-banner">
      <FlaskConical size={15} />
      <span>
        Mock data mode — all jobs, candidates and match results shown here are fictional fixtures.
        Matching outputs are simulated for development and are not real AI predictions.
      </span>
    </div>
  );
}
