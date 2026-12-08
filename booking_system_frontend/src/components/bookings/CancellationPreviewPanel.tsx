import { RotateCcw, Ticket, XCircle } from 'lucide-react';
import type { CancellationPreview } from '../../types';
import { LoadingSpinner } from '../common';
import { formatCurrency } from '../../utils/formatters';

interface CancellationPreviewPanelProps {
  preview: CancellationPreview | null;
  isLoading: boolean;
  error: string | null;
}

const badgeClass = (preview: CancellationPreview): string => {
  if (preview.refund_percent === 100) return 'bg-alien-green/10 text-alien-green';
  if (preview.refund_percent > 0) return 'bg-solar-orange/10 text-solar-orange';
  if (preview.credit_percent > 0) return 'bg-cosmic-purple/10 text-cosmic-purple';
  return 'bg-star-white/10 text-star-white/70';
};

export const CancellationPreviewPanel = ({ preview, isLoading, error }: CancellationPreviewPanelProps) => {
  if (isLoading) {
    return <LoadingSpinner size="sm" text="Calculating refund..." />;
  }

  if (error) {
    return (
      <p role="alert" className="rounded-md bg-nebula-pink/10 px-3 py-2 text-sm text-nebula-pink">
        {error} You can still cancel this booking.
      </p>
    );
  }

  if (!preview) return null;

  const segments = [
    { key: 'refund', percent: preview.refund_percent, className: 'bg-alien-green' },
    { key: 'credit', percent: preview.credit_percent, className: 'bg-cosmic-purple' },
    { key: 'fee', percent: preview.fee_percent, className: 'bg-solar-orange' },
    { key: 'forfeit', percent: preview.forfeit_percent, className: 'bg-star-white/20' },
  ];

  const rows = [
    { key: 'refund', label: 'Refund', amount: preview.refund_amount, percent: preview.refund_percent, Icon: RotateCcw },
    { key: 'credit', label: 'Travel credit', amount: preview.travel_credit_amount, percent: preview.credit_percent, Icon: Ticket },
    { key: 'fee', label: 'Cancellation fee', amount: preview.fee_amount, percent: preview.fee_percent, Icon: XCircle },
    { key: 'forfeit', label: 'Forfeited', amount: preview.forfeit_amount, percent: preview.forfeit_percent, Icon: XCircle },
  ].filter((row) => row.percent > 0);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <span className={`rounded-full px-3 py-1 text-xs font-medium ${badgeClass(preview)}`}>
          {preview.policy_badge}
        </span>
        <span className="eyebrow">Estimated · {preview.policy_tier}</span>
      </div>

      <div
        className="flex h-2 w-full overflow-hidden rounded-full bg-star-white/10"
        role="img"
        aria-label={`Of ${formatCurrency(preview.price_paid)} paid: ${preview.refund_percent}% refund, ${preview.credit_percent}% travel credit, ${preview.fee_percent}% fee, ${preview.forfeit_percent}% forfeited`}
      >
        {segments
          .filter((s) => s.percent > 0)
          .map((s) => (
            <div key={s.key} className={s.className} style={{ width: `${s.percent}%` }} />
          ))}
      </div>

      <ul className="space-y-2 text-sm">
        {rows.map(({ key, label, amount, percent, Icon }) => (
          <li key={key} className="flex items-center justify-between text-star-white/70">
            <span className="flex items-center gap-2">
              <Icon size={14} aria-hidden="true" />
              {label} ({percent}%)
            </span>
            <span>{formatCurrency(amount)}</span>
          </li>
        ))}
      </ul>

      <div className="flex items-center justify-between border-t border-star-white/10 pt-3 text-sm font-medium text-star-white">
        <span>You'll receive back</span>
        <span>{formatCurrency(preview.refund_amount)}</span>
      </div>
      {preview.travel_credit_amount > 0 && (
        <p className="text-xs text-star-white/55">
          Plus {formatCurrency(preview.travel_credit_amount)} as travel credit. Estimate only; no payment is processed.
        </p>
      )}
    </div>
  );
};
