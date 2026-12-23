import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer
} from 'recharts';
import { SCORE_COMPONENTS, COMPONENT_LABELS, hasScore } from '../utils/scoreUtils';

// Radar chart over the supplied component scores.
// Unavailable components are plotted as 0 with an explicit "N/A" tick label
// so the gap stays visible; the numeric pills elsewhere still show N/A.
export default function CandidateScoreRadar({ scores }) {
  const data = SCORE_COMPONENTS.map((component) => ({
    component: `${COMPONENT_LABELS[component]}${hasScore(scores?.[component]) ? '' : ' (N/A)'}`,
    value: hasScore(scores?.[component]) ? Number(scores[component]) : 0
  }));

  return (
    <div className="chart-block">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#e3e7f0" />
          <PolarAngleAxis dataKey="component" tick={{ fill: '#46506e', fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fill: '#7a8299', fontSize: 10 }} angle={90} />
          <Radar name="Component score" dataKey="value" stroke="#4f46e5" fill="#4f46e5" fillOpacity={0.22} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
