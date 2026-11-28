export default function PlanCard({ plan, selected, onSelect, disabled }) {
  return (
    <button type="button" className={`plan ${selected ? "plan-selected" : ""}`} onClick={() => onSelect(plan)} disabled={disabled} aria-pressed={selected}>
      <span className="plan-amt">₹{plan.amount}</span>
      <span className="plan-meta">
        <strong>{plan.name}</strong>
        <span>{plan.validity_days} days validity</span>
      </span>
      <span className="plan-tag">Sample demo plan</span>
    </button>
  );
}
