import type { ReactNode } from 'react';
import { ArrowLeftRight, Ban, Ticket, Undo2, XCircle } from 'lucide-react';
import type { CancellationPreview } from '../../types';
import { formatCurrency } from '../../utils/formatters';

interface CancellationBreakdownProps {
  preview: CancellationPreview;
}

const Row = ({ icon, label, amount, color }: { icon: ReactNode; label: string; amount: number; color: string }) => (
  <li className="flex items-center justify-between gap-4 text-sm">
    <span className="flex items-center gap-2.5 text-star-white/70">
      <span style={{ color }}>{icon}</span>
      {label}
    </span>
    <span className="font-mono tabular-nums text-star-white">{formatCurrency(amount)}</span>
  </li>
);

export const CancellationBreakdown = ({ preview }: CancellationBreakdownProps) => {
  const bands = [
    { key: 'refund', amount: preview.refund_amount, color: '#10B981' },
    { key: 'fee', amount: preview.fee_amount, color: '#EC4899' },
    { key: 'credit', amount: preview.credit_amount, color: '#6366F1' },
    { key: 'kept', amount: preview.not_returned_amount, color: '#F59E0B' },
  ].filter((band) => band.amount > 0);

  const badgeColor = preview.tier === 'full_refund' ? '#10B981' : preview.tier === 'non_refundable' ? '#F59E0B' : '#6366F1';

  return (
    <div className="space-y-4">
      <span
        className="inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.18em]"
        style={{ color: badgeColor, borderColor: `${badgeColor}66`, backgroundColor: `${badgeColor}1A` }}
      >
        {preview.tier_label}
      </span>

      <p className="text-sm text-star-white/70">{preview.policy_text}</p>

      {/* Decorative proportion bar; every band is also listed as text below. */}
      <div className="flex h-2 overflow-hidden rounded-full bg-white/10" aria-hidden>
        {bands.map((band) => (
          <div key={band.key} style={{ width: `${(band.amount / preview.price_paid) * 100}%`, backgroundColor: band.color }} />
        ))}
      </div>

      <ul className="space-y-2.5">
        <Row icon={<Undo2 size={16} />} label="Refund" amount={preview.refund_amount} color="#10B981" />
        <Row icon={<XCircle size={16} />} label="Cancellation fee" amount={preview.fee_amount} color="#EC4899" />
        <Row icon={<Ticket size={16} />} label="Kept as travel credit" amount={preview.credit_amount} color="#6366F1" />
        {preview.not_returned_amount > 0 && (
          <Row icon={<Ban size={16} />} label="Not returned" amount={preview.not_returned_amount} color="#F59E0B" />
        )}
      </ul>

      <div className="flex items-center justify-between gap-4 border-t border-white/10 pt-4">
        <span className="flex items-center gap-2.5 text-sm font-medium text-star-white">
          <ArrowLeftRight size={16} className="text-star-white/55" />
          You&apos;ll receive back
        </span>
        <span className="font-mono text-lg tabular-nums text-star-white">{formatCurrency(preview.refund_amount)}</span>
      </div>
    </div>
  );
};
